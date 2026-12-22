// QSPI sequences, timing, touch mapping and ID probe based on Waveshare
// ESP32-S3-Touch-AMOLED-1.43, examples/esp-idf/07_LVGL_Test (Apache 2.0).
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_sh8601.h"
#include "esp_lcd_panel_ops.h"
#include "esp_log.h"
#include "read_lcd_id_bsp.h"

enum { W = 466, H = 24 };
static SemaphoreHandle_t ready;
static esp_lcd_panel_handle_t lcd;
static i2c_master_dev_handle_t touch, imu;
static int offset;
static uint16_t *stripe[2];
static const sh8601_lcd_init_cmd_t sh[] = {
    {0x11,NULL,0,120}, {0x44,(uint8_t[]){1,0xd1},2,0},
    {0x35,(uint8_t[]){0},1,0}, {0x53,(uint8_t[]){0x20},1,10},
    {0x51,(uint8_t[]){0},1,10}, {0x29,NULL,0,10}, {0x51,(uint8_t[]){0xc8},1,0}
};
static const sh8601_lcd_init_cmd_t co[] = {
    {0x11,NULL,0,80}, {0xc4,(uint8_t[]){0x80},1,0},
    {0x53,(uint8_t[]){0x20},1,1}, {0x63,(uint8_t[]){0xff},1,1},
    {0x51,(uint8_t[]){0},1,1}, {0x29,NULL,0,10}, {0x51,(uint8_t[]){0xc8},1,0}
};

static bool sent(esp_lcd_panel_io_handle_t io, esp_lcd_panel_io_event_data_t *evt, void *ctx) {
    BaseType_t wake = pdFALSE;
    xSemaphoreGiveFromISR(ready, &wake);
    return wake == pdTRUE;
}

void panel_begin(void) {
    int id=read_lcd_id();
    bool is_sh=id==0x86;
    offset=is_sh ? 0 : 6;
    ready=xSemaphoreCreateBinary();
    assert(ready);
    xSemaphoreGive(ready);
    for(int i=0;i<2;i++){
        stripe[i]=heap_caps_malloc(W*H*2,MALLOC_CAP_DMA|MALLOC_CAP_INTERNAL);
        assert(stripe[i]);
    }
    const spi_bus_config_t bus=SH8601_PANEL_BUS_QSPI_CONFIG(10,11,12,13,14,W*H*2);
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST,&bus,SPI_DMA_CH_AUTO));
    esp_lcd_panel_io_handle_t io;
    const esp_lcd_panel_io_spi_config_t cfg=SH8601_PANEL_IO_QSPI_CONFIG(9,sent,NULL);
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)SPI2_HOST,&cfg,&io));
    sh8601_vendor_config_t vendor={
        .flags.use_qspi_interface=1,
        .init_cmds=is_sh ? sh : co,
        .init_cmds_size=is_sh ? sizeof(sh)/sizeof(sh[0]) : sizeof(co)/sizeof(co[0])
    };
    const esp_lcd_panel_dev_config_t panel={.reset_gpio_num=21,
        .rgb_ele_order=LCD_RGB_ELEMENT_ORDER_RGB,.bits_per_pixel=16,.vendor_config=&vendor};
    ESP_ERROR_CHECK(esp_lcd_new_panel_sh8601(io,&panel,&lcd));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(lcd));
    ESP_ERROR_CHECK(esp_lcd_panel_init(lcd));
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(lcd,true));

    i2c_master_bus_handle_t i2c;
    i2c_master_bus_config_t bc={.i2c_port=0,.sda_io_num=47,.scl_io_num=48,
        .clk_source=I2C_CLK_SRC_DEFAULT,.glitch_ignore_cnt=7,.flags.enable_internal_pullup=true};
    ESP_ERROR_CHECK(i2c_new_master_bus(&bc,&i2c));
    i2c_device_config_t tc={.device_address=0x38,.scl_speed_hz=400000};
    ESP_ERROR_CHECK(i2c_master_bus_add_device(i2c,&tc,&touch));
    uint8_t mode[]={0,0};
    // The first bus access can wake a sleeping FT3168. Allow it to
    // acknowledge before writing normal mode after a warm USB reset.
    esp_err_t err=ESP_FAIL;
    for(int attempt=0;attempt<5 && err!=ESP_OK;attempt++){
        vTaskDelay(pdMS_TO_TICKS(15));
        err=i2c_master_probe(i2c,0x38,30);
        if(err==ESP_OK)err=i2c_master_transmit(touch,mode,2,100);
    }
    // QMI8658 motion sensor on the same bus: auto-increment, 4 g, 125 Hz, accelerometer on.
    for(int address=0x6a;address<=0x6b && !imu;address++){
        uint8_t reg=0, who=0;
        i2c_device_config_t ic={.device_address=address,.scl_speed_hz=400000};
        if(i2c_master_probe(i2c,address,30)!=ESP_OK || i2c_master_bus_add_device(i2c,&ic,&imu)!=ESP_OK) continue;
        if(i2c_master_transmit_receive(imu,&reg,1,&who,1,50)!=ESP_OK || who!=0x05){
            i2c_master_bus_rm_device(imu);imu=NULL;continue;
        }
        const uint8_t setup[][2]={{0x02,0x40},{0x03,0x16},{0x08,0x01}};
        for(int i=0;i<3;i++) i2c_master_transmit(imu,setup[i],2,50);
    }
    ESP_LOGI("ASK","panel=0x%02x offset=%d touch=0x38 %s motion=%s",id,offset,esp_err_to_name(err),imu?"yes":"no");
}

// Raw acceleration in g along the chip's own axes.
int panel_motion(float *out) {
    uint8_t reg=0x35, d[6];
    if(!imu || i2c_master_transmit_receive(imu,&reg,1,d,6,20)!=ESP_OK) return 0;
    for(int i=0;i<3;i++) out[i]=(int16_t)(d[2*i]|d[2*i+1]<<8)/8192.f;
    return 1;
}

// Waveshare's LV_DISP_ROT_270 mapping. Return -1 on a bus glitch so a
// missed sample cannot end a gesture.
int panel_touch(int *x,int *y) {
    uint8_t reg=2, data[5];
    if(i2c_master_transmit_receive(touch,&reg,1,data,5,20)!=ESP_OK) return -1;
    if(!(data[0]&15)) return 0;
    int a=((data[1]&15)<<8)|data[2], b=((data[3]&15)<<8)|data[4];
    if(a>=W || b>=W) return -1;
    *x=b; *y=W-1-a;
    return 1;
}

// Rotate while copying into alternate internal DMA stripes. Only one
// transfer owns the SPI panel at a time, including across frame boundaries.
void panel_show(const uint16_t *pixels) {
    static int idx;
    for(int r=0;r<W;r+=H) {
        int n=(W-r<H ? W-r : H);
        uint16_t *out=stripe[idx];
        idx^=1;
        for(int y=0;y<W;y++){
            const uint16_t *src=pixels+y*W+r;
            for(int j=0;j<n;j++) out[j*W+W-1-y]=__builtin_bswap16(src[j]);
        }
        if(!xSemaphoreTake(ready,pdMS_TO_TICKS(3000))) abort();
        ESP_ERROR_CHECK(esp_lcd_panel_draw_bitmap(lcd,offset,r,offset+W,r+n,out));
    }
}
