#pragma once
#include "draw.h"
#include "runtime.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_http_server.h"
#include "esp_netif_sntp.h"
#include "esp_partition.h"
#include "esp_attr.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "mbedtls/gcm.h"
#include <atomic>
#include <sys/time.h>
#include <ctime>
namespace live {
struct Config { wifi_config_t wifi; uint8_t key[32]; };
// Sent ahead of the program, inside the same encrypted message.
struct Header { char id[24]; int32_t offset; uint32_t epoch; };
struct Installed { Header from; uint32_t size; uint8_t slot; };
struct Motion { float x,y,z; bool shaken; };
constexpr size_t programLimit=3<<20, chunk=4096;

static FlashVM *vm;
static uint8_t *program;
static Installed installed{};
static Config config{};
static bool provisioned;
static nvs_handle_t store;
static QueueHandle_t arrivals;
static uint32_t began,savedAt,taps;
static std::atomic<uint32_t> address{0},signal{0},drops{0};
static std::atomic<int> receiving{-1};
static char label[40];
static std::atomic<bool> stopRequested{false};
// Survives a crash but not a power cut. Stops a program that crash-loops.
RTC_NOINIT_ATTR static uint32_t crashes,crashesCheck;
static void countCrashes(uint32_t n){crashes=n;crashesCheck=n^0xAF15AF15;}

static uint32_t ms(){return esp_timer_get_time()/1000;}
static const esp_partition_t *slotPartition(int i){
 return esp_partition_find_first(ESP_PARTITION_TYPE_DATA,(esp_partition_subtype_t)0x40,i?"slot_b":"slot_a");
}
static int64_t localTime(){
 time_t t=time(nullptr);
 return t<1700000000?0:int64_t(t)+installed.from.offset;
}
static void keepValues(){
 if(!vm||!af_dirty(vm))return;
 static uint8_t values[AF_SAVE_MAX];
 size_t n=af_saved(vm,values);
 nvs_set_blob(store,"values",values,n);nvs_commit(store);
}
// Main task only. The program runs from a PSRAM copy, never from flash.
static void launch(){
 af_destroy(vm);vm=nullptr;free(program);program=nullptr;
 if(!installed.size)return;
 program=(uint8_t*)heap_caps_malloc(installed.size,MALLOC_CAP_SPIRAM);
 if(!program||esp_partition_read(slotPartition(installed.slot),0,program,installed.size)!=ESP_OK)return;
 vm=af_open(program,installed.size,esp_random());
 static uint8_t values[AF_SAVE_MAX];
 size_t n=sizeof values;
 if(nvs_get_blob(store,"values",values,&n)==ESP_OK)af_restore(vm,values,n);
 taps=0;began=ms();
}
// HTTP task. Runs an incoming program straight from its flash slot.
static bool trial(const Installed &next,char *problem,size_t size){
 const void *data;esp_partition_mmap_handle_t map;
 if(esp_partition_mmap(slotPartition(next.slot),0,next.size,ESP_PARTITION_MMAP_DATA,&data,&map)!=ESP_OK){
  snprintf(problem,size,"Could not read the program back");return false;
 }
 auto test=af_open(data,next.size,1);
 auto px=(uint16_t*)heap_caps_malloc(W*W*2,MALLOC_CAP_SPIRAM);
 if(px){
  af_clock(test,localTime());
  af_draw(test,px,0);af_press(test,C,C);af_draw(test,px,.04);af_release(test,C,C,1);af_draw(test,px,.12);
 }
 snprintf(problem,size,"%s",px?af_error(test):"Not enough memory");
 free(px);af_destroy(test);esp_partition_munmap(map);
 return !*problem;
}
static void tick(uint32_t now,bool down,int x,int y,const Motion &m){
 static bool touching,moved,held;
 static uint32_t pressed;static int sx,sy,lx,ly;
 Installed next;
 if(xQueueReceive(arrivals,&next,0)){
  // Saved values belong to one device idea. Its own updates keep them.
  keepValues();
  if(strncmp(next.from.id,installed.from.id,sizeof next.from.id)){nvs_erase_key(store,"values");nvs_commit(store);}
  installed=next;countCrashes(0);launch();touching=false;signal=0;
  printf("AF installed id=%.24s bytes=%u\n",installed.from.id,(unsigned)installed.size);
 }
 if(!vm){touching=down;return;}
 af_tilt(vm,m.x,m.y,m.z);
 if(m.shaken)af_shake(vm);
 bool showing=signal.load()||receiving.load()>=0;
 if(down&&!touching&&!showing){
  pressed=now;sx=lx=x;sy=ly=y;moved=held=false;touching=true;
  af_press(vm,x,y);
 }else if(down&&touching){
  if(abs(x-sx)+abs(y-sy)>18)moved=true;
  if((x!=lx||y!=ly)&&!held){lx=x;ly=y;af_drag(vm,x,y);}
  if(!moved&&now-pressed>=7000&&!held){held=true;keepValues();launch();}
 }else if(!down&&touching){
  touching=false;
  if(!held){
   bool tapped=!moved&&now-pressed<650;
   af_release(vm,lx,ly,tapped);
   if(tapped){taps++;printf("AF tap x=%d y=%d taps=%u ok=%d\n",lx,ly,(unsigned)taps,!*af_error(vm));}
  }
 }
 stopRequested=touching&&!moved&&now-pressed>=4000;
 // Keep a change within a second, so unplugging is safe, but write flash at most every five.
 static uint32_t due;
 if(!due&&af_dirty(vm))due=std::max<uint32_t>(now+700,savedAt+5000);
 if(due&&now>=due){due=0;savedAt=now;keepValues();}
 if(crashes&&now-began>15000)countCrashes(0);
}
static void ip(char *buf,size_t size){
 esp_ip4_addr_t a{address.load()};
 if(a.addr)snprintf(buf,size,IPSTR,IP2STR(&a));
 else snprintf(buf,size,"%s",provisioned?"Connecting...":"Set up via USB");
}
static void listening(Canvas &d,float t){
 constexpr Color light=rgb(0xff8a1f),deep=rgb(0xff6a00);
 float travel=t*1.52f;
 d.clear(light);
 for(int i=5;i>=0;i--)d.bam(C,208,156+(i+travel-floorf(travel))*193,0,((i+int(travel))&1)?light:deep);
 d.bam(C,208,237+22*sinf(13*t)*sinf(4.3f*t),.05f*sinf(t*5));
 for(int i=-3;i<=3;i++){int h=9+(31-abs(i)*6)*(.5f+.5f*sinf(13*t+i*1.6f));d.line(C+i*16,208-h,C+i*16,208+h,9,ink);}
 d.text("Listening",C,368,43,ink,307);
}
static void working(Canvas &d,float t,const char *what,int percent){
 d.clear(ink);
 if(percent>=0){d.arc(C,C,214,-pi/2,tau,8,rgb(0x2a2a2a));d.arc(C,C,214,-pi/2,tau*std::max(1,percent)/100,8,yellow);}
 else d.arc(C,C,214,t*3,tau*.23f,8,yellow);
 d.bam(C,198,224+12*sinf(6*t),.1f*sinf(4*t));
 d.text(what,C,360,38,white,310);
}
static void draw(uint16_t *pixels,uint32_t now){
 Canvas d{pixels};
 char b[48];
 uint32_t state=signal.load();
 int percent=receiving.load();
 if(state&&int32_t((state&~3u)-now)<=0){signal=0;state=0;}
 float t=(now%600000)*.001f;
 if(percent>=0){working(d,t,"Receiving",percent);return;}
 if(state){
  if((state&3)==1)listening(d,t);else working(d,t,*label?label:"Building",-1);
  return;
 }
 if(!vm||stopRequested){
  d.clear(ink);d.bam(C,147,141,0,yellow);
  d.text("Askflash",C,266,48,white);
  ip(b,sizeof b);d.text(b,C,333,32,sky,359);
  d.text(vm?"Keep holding to restart":"Ask for a device in the app",C,384,20,white,262);
  return;
 }
 af_clock(vm,localTime());
 af_draw(vm,pixels,(now-began)*.001);
 if(*af_error(vm)){
  static bool told;if(!told){told=true;printf("AF error %s\n",af_error(vm));}
  d.clear(ink);d.text("This one stopped",C,203,40,yellow,372);
  d.text("Change it in the app",C,279,28,white,320);
 }
}
// Wire format: nonce, ciphertext, tag. Each request spends a fresh challenge,
// and the reply is bound to that same challenge.
static uint8_t challenge[16];
static bool pending;
static esp_err_t issue(httpd_req_t *req){
 esp_fill_random(challenge,sizeof challenge);pending=true;
 httpd_resp_set_hdr(req,"Cache-Control","no-store");
 httpd_resp_set_type(req,"application/octet-stream");
 return httpd_resp_send(req,(const char*)challenge,sizeof challenge);
}
static bool take(httpd_req_t *req,uint8_t *to,size_t n){
 for(int misses=0;n;){
  int got=httpd_req_recv(req,(char*)to,n);
  if(got==HTTPD_SOCK_ERR_TIMEOUT&&++misses<4)continue;
  if(got<=0)return false;
  to+=got;n-=got;misses=0;
 }
 return true;
}
static esp_err_t answer(httpd_req_t *req,const char *text){
 uint8_t out[256],aad[17];
 size_t n=std::min<size_t>(strlen(text),sizeof out-28);
 esp_fill_random(out,12);memcpy(aad,challenge,16);aad[16]=1;
 mbedtls_gcm_context g;mbedtls_gcm_init(&g);
 int err=mbedtls_gcm_setkey(&g,MBEDTLS_CIPHER_ID_AES,config.key,256);
 if(!err)err=mbedtls_gcm_crypt_and_tag(&g,MBEDTLS_GCM_ENCRYPT,n,out,12,aad,17,(const uint8_t*)text,out+12,16,out+12+n);
 mbedtls_gcm_free(&g);
 if(err)return httpd_resp_send_500(req);
 httpd_resp_set_type(req,"application/octet-stream");
 return httpd_resp_send(req,(const char*)out,n+28);
}
static esp_err_t refuse(httpd_req_t *req){return httpd_resp_send_err(req,HTTPD_403_FORBIDDEN,"Pair again");}
static void setClock(uint32_t epoch,int32_t offset){
 if(epoch<1700000000||abs(offset)>54000)return;
 timeval tv{(time_t)epoch,0};settimeofday(&tv,nullptr);
 if(offset!=installed.from.offset&&installed.size){
  installed.from.offset=offset;nvs_set_blob(store,"installed",&installed,sizeof installed);nvs_commit(store);
 }
}
static esp_err_t command(httpd_req_t *req){
 uint8_t data[128];char plain[101]{};
 int n=int(req->content_len)-28;
 if(!pending||n<1||n>100)return httpd_resp_send_err(req,HTTPD_400_BAD_REQUEST,"Request a challenge");
 if(!take(req,data,n+28))return ESP_FAIL;
 pending=false;
 mbedtls_gcm_context g;mbedtls_gcm_init(&g);
 int err=mbedtls_gcm_setkey(&g,MBEDTLS_CIPHER_ID_AES,config.key,256);
 if(!err)err=mbedtls_gcm_auth_decrypt(&g,n,data,12,challenge,16,data+12+n,16,data+12,(uint8_t*)plain);
 mbedtls_gcm_free(&g);
 if(err)return refuse(req);
 unsigned long epoch;long offset;
 if(sscanf(plain,"time %lu %ld",&epoch,&offset)==2){setClock(epoch,offset);return answer(req,"ok");}
 if(!strcmp(plain,"info")){
  char b[80];snprintf(b,sizeof b,"%.24s",installed.size?installed.from.id:"");return answer(req,b);
 }
 bool work=!strncmp(plain,"work",4),listen=!strcmp(plain,"listen");
 if(!work&&!listen&&strcmp(plain,"idle"))return answer(req,"unknown");
 if(work){
  char *p=label;
  for(const char *s=plain[4]==' '?plain+5:"";*s&&p<label+sizeof label-1;s++)if(*s>=32&&*s<127)*p++=*s;
  *p=0;
 }
 signal=work||listen?((ms()+30000)&~3u)|(listen?1u:2u):0;
 return answer(req,"ok");
}
struct Receiving { Receiving(){receiving=0;} ~Receiving(){receiving=-1;} };
static esp_err_t install(httpd_req_t *req){
 static uint8_t in[chunk],out[chunk];
 size_t total=req->content_len;
 if(!pending||total<sizeof(Header)+48+28||total>programLimit+sizeof(Header)+28)return httpd_resp_send_err(req,HTTPD_400_BAD_REQUEST,"Request a challenge");
 pending=false;
 Receiving shown;
 uint8_t nonce[12],tag[16],want[16];
 if(!take(req,nonce,12))return ESP_FAIL;
 Installed next{};
 next.size=total-28-sizeof(Header);next.slot=installed.size?!installed.slot:0;
 auto part=slotPartition(next.slot);
 if(!part)return httpd_resp_send_500(req);
 mbedtls_gcm_context g;mbedtls_gcm_init(&g);
 int err=mbedtls_gcm_setkey(&g,MBEDTLS_CIPHER_ID_AES,config.key,256);
 if(!err)err=mbedtls_gcm_starts(&g,MBEDTLS_GCM_DECRYPT,nonce,12);
 if(!err)err=mbedtls_gcm_update_ad(&g,challenge,16);
 size_t produced;
 if(!err&&!take(req,in,sizeof(Header)))err=1;
 if(!err)err=mbedtls_gcm_update(&g,in,sizeof(Header),(uint8_t*)&next.from,sizeof(Header),&produced);
 // Written to the spare slot only. Nothing starts it until the tag checks out.
 for(size_t at=0;!err&&at<next.size;){
  size_t n=std::min<size_t>(chunk,next.size-at);
  if(at%65536==0&&esp_partition_erase_range(part,at,std::min<size_t>(65536,part->size-at))!=ESP_OK)err=1;
  else if(!take(req,in,n))err=1;
  else err=mbedtls_gcm_update(&g,in,n,out,sizeof out,&produced);
  if(!err&&esp_partition_write(part,at,out,(n+3)&~3u)!=ESP_OK)err=1;
  at+=n;receiving=at*100/next.size;
 }
 if(!err&&!take(req,tag,16))err=1;
 if(!err)err=mbedtls_gcm_finish(&g,out,sizeof out,&produced,want,16);
 mbedtls_gcm_free(&g);
 uint8_t differs=err!=0;
 for(int i=0;!err&&i<16;i++)differs|=tag[i]^want[i];
 if(differs)return refuse(req);
 next.from.id[sizeof next.from.id-1]=0;
 char problem[200];
 if(!trial(next,problem,sizeof problem))return answer(req,problem);
 setClock(next.from.epoch,installed.from.offset);
 if(nvs_set_blob(store,"installed",&next,sizeof next)!=ESP_OK||nvs_commit(store)!=ESP_OK)return answer(req,"Could not save it");
 xQueueOverwrite(arrivals,&next);
 return answer(req,"installed");
}
// The system event task has a small stack. Report from the main loop instead.
static void wifiEvent(void*,esp_event_base_t base,int32_t id,void *data){
 if(base==IP_EVENT)address=((ip_event_got_ip_t*)data)->ip_info.ip.addr;
 else if(id==WIFI_EVENT_STA_DISCONNECTED){address=0;drops++;esp_wifi_connect();}
 else if(id==WIFI_EVENT_STA_START)esp_wifi_connect();
}
static void report(){
 static uint32_t shown=0,lost=0;
 uint32_t a=address.load(),n=drops.load();
 if(n!=lost){lost=n;printf("AF reconnecting drops=%u\n",(unsigned)n);}
 if(a!=shown){shown=a;char b[40];ip(b,sizeof b);printf("AF online %s\n",b);}
}
static void begin(){
 arrivals=xQueueCreate(1,sizeof(Installed));assert(arrivals);
 ESP_ERROR_CHECK(nvs_flash_init());ESP_ERROR_CHECK(nvs_open("askflash",NVS_READWRITE,&store));
 countCrashes(crashesCheck==(crashes^0xAF15AF15)?crashes+1:1);
 size_t len=sizeof installed;
 if(nvs_get_blob(store,"installed",&installed,&len)!=ESP_OK||len!=sizeof installed||installed.size>programLimit)installed={};
 if(crashes<=3)launch();
 else printf("AF program skipped after repeated crashes\n");
 len=sizeof(config);
 if(nvs_get_blob(store,"station",&config,&len)!=ESP_OK||len!=sizeof(config))return;
 provisioned=true;
 ESP_ERROR_CHECK(esp_netif_init());ESP_ERROR_CHECK(esp_event_loop_create_default());
 esp_netif_create_default_wifi_sta();
 wifi_init_config_t c=WIFI_INIT_CONFIG_DEFAULT();ESP_ERROR_CHECK(esp_wifi_init(&c));
 ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
 ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT,ESP_EVENT_ANY_ID,wifiEvent,nullptr));
 ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT,IP_EVENT_STA_GOT_IP,wifiEvent,nullptr));
 ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
 ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA,&config.wifi));
 ESP_ERROR_CHECK(esp_wifi_start());
 esp_sntp_config_t sntp=ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
 ESP_ERROR_CHECK(esp_netif_sntp_init(&sntp));
 httpd_handle_t server=nullptr;httpd_config_t h=HTTPD_DEFAULT_CONFIG();
 h.stack_size=24576;h.server_port=8080;h.lru_purge_enable=true;h.recv_wait_timeout=3;
 ESP_ERROR_CHECK(httpd_start(&server,&h));
 httpd_uri_t u{};u.uri="/challenge";u.method=HTTP_GET;u.handler=issue;
 ESP_ERROR_CHECK(httpd_register_uri_handler(server,&u));
 u.uri="/app";u.method=HTTP_POST;u.handler=command;
 ESP_ERROR_CHECK(httpd_register_uri_handler(server,&u));
 u.uri="/install";u.handler=install;
 ESP_ERROR_CHECK(httpd_register_uri_handler(server,&u));
}
static int unhex(char *str,uint8_t *dst,int maxlen){
 int n=strlen(str);
 if(!n||n%2||n>maxlen*2)return -1;
 const char *alpha="0123456789abcdef";
 for(int i=0;i<n;i+=2){
  auto a=strchr(alpha,str[i]),b=strchr(alpha,str[i+1]);
  if(!a||!b)return -1;
  dst[i/2]=(a-alpha)*16+(b-alpha);
 }
 return n/2;
}
static void setup(char *args){
 Config c{};
 auto a=strtok(args," "),b=strtok(nullptr," "),k=strtok(nullptr," ");
 if(!a||!b||!k||unhex(a,c.wifi.sta.ssid,32)<1||unhex(b,c.wifi.sta.password,63)<8||unhex(k,c.key,32)!=32)return;
 c.wifi.sta.threshold.authmode=WIFI_AUTH_WPA2_PSK;
 c.wifi.sta.pmf_cfg.capable=true;
 if(nvs_set_blob(store,"station",&c,sizeof c)==ESP_OK&&nvs_commit(store)==ESP_OK){
  printf("AF paired\n");vTaskDelay(pdMS_TO_TICKS(160));esp_restart();
 }
}
static void status(const Motion &m){
 char buf[40];ip(buf,sizeof buf);
 printf("AF program id=%.24s bytes=%u taps=%u state=%s\n",installed.from.id,(unsigned)installed.size,(unsigned)taps,!vm?"none":*af_error(vm)?af_error(vm):"running");
 printf("AF motion x=%.2f y=%.2f z=%.2f clock=%lld\n",m.x,m.y,m.z,(long long)localTime());
 printf("AF live ip=%s\n",buf);
}
}
