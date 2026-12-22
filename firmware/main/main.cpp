#include <cstdio>
#include <cstring>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_heap_caps.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "live.h"

extern "C" {
    void panel_begin(void);
    void panel_show(const uint16_t *pixels);
    int panel_touch(int *x,int *y);
    int panel_motion(float *axes);
}

static uint32_t virtualStart,virtualLength;
static int vx=233,vy=233;
static bool capture,virtualShake;
using live::ms;
static live::Motion motion{0,0,1,false};
// USB provisioning, status and repeatable tap events.
static void commands(uint32_t now){
    static char line[320];
    static unsigned used;
    for(int count=0;count<96;count++){
        int ch=getchar();
        if(ch<0){clearerr(stdin);break;}
        if(ch=='\r'||ch=='\n'){
            line[used]=0;used=0;
            if(strncmp(line,"AF ",3))continue;
            int x,y,dt;
            if(!strcmp(line+3,"frame"))capture=true;
            else if(!strcmp(line+3,"status"))live::status(motion);
            else if(!strcmp(line+3,"shake"))virtualShake=true;
            else if(!strncmp(line+3,"setup ",6))live::setup(line+9);
            else if(sscanf(line+3,"touch %d %d %d",&x,&y,&dt)==3&&x>=0&&x<466&&y>=0&&y<466&&dt>=80&&dt<=10000){
                vx=x;vy=y;virtualStart=now;virtualLength=dt;
            }
        }else if(used<sizeof(line)-1)line[used++]=char(ch);
    }
}

// Two framebuffers keep scan-out on core 1 while core 0 draws the next
// scene. Queue ownership prevents partial frames or skipped input edges.
static QueueHandle_t freeFrames,drawnFrames;
static void display(void*){
    uint16_t *frame;
    while(true){
        xQueueReceive(drawnFrames,&frame,portMAX_DELAY);
        panel_show(frame);
        xQueueSend(freeFrames,&frame,portMAX_DELAY);
        vTaskDelay(pdMS_TO_TICKS(1));
    }
}

struct Touch { uint32_t time; int x,y; bool down; unsigned good,errors; live::Motion motion; };
static QueueHandle_t touches;
// Gravity is a slow average. A shake is three sharp jolts within 700 ms.
static live::Motion feel(uint32_t now){
    static live::Motion m{0,0,1,false};
    static uint32_t jolts[3],quiet;
    static bool sharp;
    float a[3];
    m.shaken=false;
    if(!panel_motion(a))return m;
    float x=a[1],y=-a[0],z=-a[2];
    float jump=sqrtf((x-m.x)*(x-m.x)+(y-m.y)*(y-m.y)+(z-m.z)*(z-m.z));
    if(jump>1.1f&&!sharp){
        sharp=true;jolts[0]=jolts[1];jolts[1]=jolts[2];jolts[2]=now;
        if(jolts[0]&&now-jolts[0]<700&&now-quiet>900){m.shaken=true;quiet=now;}
    }else if(jump<.6f)sharp=false;
    m.x+=(x-m.x)*.2f;m.y+=(y-m.y)*.2f;m.z+=(z-m.z)*.2f;
    return m;
}
static void sample(void*){
    Touch t{};
    uint32_t lastContact=0;
    int round=0;
    while(true){
        int pressed=panel_touch(&t.x,&t.y);
        if(pressed<0){
            vTaskDelay(pdMS_TO_TICKS(2));
            pressed=panel_touch(&t.x,&t.y);
        }
        if(pressed<0)t.errors++;else t.good++;
        t.time=ms();
        if(pressed==1){lastContact=t.time;t.down=true;}
        if(t.time-lastContact>(pressed<0?150u:36u))t.down=false;
        t.motion.shaken=false;
        if(++round%2==0)t.motion=feel(t.time);
        xQueueSend(touches,&t,portMAX_DELAY);
        vTaskDelay(pdMS_TO_TICKS(12));
    }
}

extern "C" void app_main(){
    setvbuf(stdin,nullptr,_IONBF,0);
    setvbuf(stdout,nullptr,_IONBF,0);
    freeFrames=xQueueCreate(2,sizeof(uint16_t*));
    drawnFrames=xQueueCreate(1,sizeof(uint16_t*));
    touches=xQueueCreate(16,sizeof(Touch));
    assert(freeFrames&&drawnFrames&&touches);
    for(int i=0;i<2;i++){
        auto frame=static_cast<uint16_t*>(heap_caps_malloc(466*466*2,MALLOC_CAP_SPIRAM));
        assert(frame);
        xQueueSend(freeFrames,&frame,portMAX_DELAY);
    }
    panel_begin();
    uint32_t logged=ms(),frames=0,drawing=0;
    Touch t{};
    live::begin();live::status(motion);
    if(xTaskCreatePinnedToCore(display,"panel",4096,nullptr,4,nullptr,1)!=pdPASS)abort();
    if(xTaskCreatePinnedToCore(sample,"touch",4096,nullptr,5,nullptr,0)!=pdPASS)abort();
    while(true){
        uint16_t *pixels;
        xQueueReceive(freeFrames,&pixels,portMAX_DELAY);
        while(xQueueReceive(touches,&t,0)){
            bool fake=t.time-virtualStart<virtualLength;
            motion=t.motion;
            motion.shaken|=virtualShake;virtualShake=false;
            live::tick(t.time,t.down||fake,fake?vx:t.x,fake?vy:t.y,motion);
        }
        uint32_t now=ms();
        commands(now);
        live::report();
        live::draw(pixels,now);
        drawing+=ms()-now;
        if(capture){
            capture=false;
            const char *hex="0123456789abcdef";
            for(int y=1;y<466;y+=4){
                char row[469];int i=0;
                for(int x=1;x<466;x+=4){
                    unsigned c=pixels[y*466+x];
                    for(int j=12;j>=0;j-=4)row[i++]=hex[(c>>j)&15];
                }
                row[i]=0;printf("AF row %d %s\n",y,row);
            }
        }
        xQueueSend(drawnFrames,&pixels,portMAX_DELAY);
        frames++;
        if(now-logged>=3000){
            int steps=0,area=0,memory=0;
            if(live::vm)af_cost(live::vm,&steps,&area,&memory);
            printf("AF health fps=%lu draw=%lums steps=%dk pixels=%dk touch_ok=%u errors=%u heap=%lu internal=%u\n",(unsigned long)(1000*frames/(now-logged)),(unsigned long)(drawing/frames),steps,area/1000,t.good,t.errors,(unsigned long)esp_get_free_heap_size(),(unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
            frames=drawing=0;logged=now;
        }
        vTaskDelay(pdMS_TO_TICKS(2));
    }
}
