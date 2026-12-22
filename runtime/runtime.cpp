// The same bounded Lua VM and 466px renderer run on the phone, the Mac and the S3.
#include "runtime.h"
#include "draw.h"
#include <cstdlib>
#include <new>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif
extern "C" {
#include "lua/lua.h"
#include "lua/lauxlib.h"
#include "lua/lualib.h"
}
namespace {
constexpr size_t memoryLimit=1<<20, sourceLimit=1<<16;
constexpr int hookStep=1000, frameSteps=150, setupSteps=1000, callLimit=2500, saveSlots=32;
constexpr const char *callbacks[]={"draw","tap","press","drag","release","shake"};
enum Callback { Draw, Tap, Press, Drag, Release, Shake, Callbacks };
// Bundle layout: "AFB1", u32 count, then entries, then their data. Little endian.
struct Entry { char name[24]; uint32_t kind,offset,size; uint16_t w,h; };
static_assert(sizeof(Entry)==40);
enum Kind { Source=0, Cutout=1, Opaque=2 };
struct Slot { char key[24]; uint8_t type; char text[64]; float number; };
}
struct FlashVM {
    lua_State *state{};
    size_t used{};
    int cycles{}, budget{}, calls{};
    Canvas canvas{};
    double previous{};
    const uint8_t *data{};
    const Entry *entries{};
    uint32_t count{};
    float gx{},gy{},gz{1};
    int64_t clock{};
    uint32_t seed{};
    int uses{};
    bool dirty{},blank{};
    Slot slots[saveSlots]{};
    char error[192]{};
};
namespace {
void *grow(void *block,size_t size){
    #ifdef ESP_PLATFORM
    return heap_caps_realloc(block,size,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    #else
    return realloc(block,size);
    #endif
}
void *allocate(void *ptr,void *block,size_t old,size_t size){
    auto &v=*static_cast<FlashVM*>(ptr);
    if(!block)old=0;
    if(!size){free(block);v.used-=old;return nullptr;}
    if(size>memoryLimit||v.used-old+size>memoryLimit)return nullptr;
    auto mem=grow(block,size);
    if(mem)v.used=v.used-old+size;
    return mem;
}
FlashVM &vm(lua_State *L){return **static_cast<FlashVM**>(lua_getextraspace(L));}
void limit(lua_State *L,lua_Debug*){
    if(--vm(L).cycles<=0)luaL_error(L,"Too much work in one call. Do less per frame");
}
float real(lua_State *L,int i){
    float n=luaL_checknumber(L,i);
    if(!std::isfinite(n))luaL_error(L,"Argument %d is not a finite number",i);
    return std::clamp(n,-4000.f,4000.f);
}
int arg(lua_State *L,int i){return lroundf(real(L,i));}
Color shade(lua_State *L,int i){
    if(lua_type(L,i)==LUA_TSTRING){
        const char *s=lua_tostring(L,i);
        if(*s=='#')return rgb(strtoul(s+1,nullptr,16));
    }
    return rgb((unsigned)luaL_checkinteger(L,i));
}
// A frame starts black, but skips that when the first call covers it all.
Canvas &canvas(lua_State *L,bool covers=false){
    auto &v=vm(L);
    if(!v.canvas.px)luaL_error(L,"Draw only inside draw(t,dt)");
    if(++v.calls>callLimit)luaL_error(L,"More than %d shapes in one frame",callLimit);
    if(v.blank){v.blank=false;if(!covers)v.canvas.clear(0);}
    return v.canvas;
}
int clear(lua_State *L){canvas(L,true).clear(shade(L,1));return 0;}
int gradient(lua_State *L){
    auto &d=canvas(L,true);unsigned a=luaL_checkinteger(L,1),b=luaL_checkinteger(L,2);
    for(int y=0;y<W;y++){
        unsigned c=0;
        for(int s=0;s<24;s+=8)c|=(((a>>s)&255)+int(((b>>s)&255)-((a>>s)&255))*y/(W-1))<<s;
        std::fill_n(d.px+y*W,W,rgb(c));
    }
    d.touched+=W*W/4;return 0;
}
int alpha(lua_State *L){canvas(L).alpha=std::clamp(int(real(L,1)*256),0,256);return 0;}
int circle(lua_State *L){canvas(L).dot(real(L,1),real(L,2),real(L,3),shade(L,4));return 0;}
int oval(lua_State *L){canvas(L).oval(real(L,1),real(L,2),real(L,3),real(L,4),shade(L,5));return 0;}
int rect(lua_State *L){
    canvas(L).rect(real(L,1),real(L,2),real(L,3),real(L,4),shade(L,5),luaL_optnumber(L,6,0));return 0;
}
int line(lua_State *L){canvas(L).line(real(L,1),real(L,2),real(L,3),real(L,4),std::max(1.f,real(L,5)),shade(L,6));return 0;}
// Degrees, clockwise, starting at twelve o'clock.
int arc(lua_State *L){
    float sweep=std::clamp(real(L,5),-360.f,360.f);
    auto &d=canvas(L);
    d.arc(real(L,1),real(L,2),std::max(1.f,real(L,3)),(real(L,4)-90)*pi/180,sweep*pi/180,std::max(1.f,real(L,6)),shade(L,7));
    return 0;
}
Pt points[128];
int list(lua_State *L,const char *what,int least,int most){
    luaL_checktype(L,1,LUA_TTABLE);
    int n=lua_rawlen(L,1)/2;
    if(n<least||n>most)luaL_error(L,"%s needs %d to %d points: {x1,y1,x2,y2,...}",what,least,most);
    for(int i=0;i<n;i++){
        lua_rawgeti(L,1,2*i+1);lua_rawgeti(L,1,2*i+2);
        points[i]={real(L,-2),real(L,-1)};lua_pop(L,2);
    }
    return n;
}
int polygon(lua_State *L){auto &d=canvas(L);int n=list(L,"polygon",3,128);d.poly(points,n,shade(L,2));return 0;}
int blob(lua_State *L){auto &d=canvas(L);int n=list(L,"blob",3,40);d.blob(points,n,shade(L,2));return 0;}
int curve(lua_State *L){
    auto &d=canvas(L);int n=list(L,"curve",2,24);
    float width=std::clamp(real(L,2),1.f,400.f),tip=lua_isnoneornil(L,4)?width:std::clamp(real(L,4),0.f,400.f);
    d.ribbon(points,n,width,tip,shade(L,3));return 0;
}
// The Askflash star.
int burst(lua_State *L){
    auto &d=canvas(L);
    d.bam(real(L,1),real(L,2),std::max(0.f,real(L,3)),luaL_optnumber(L,4,0)*pi/180,lua_isnoneornil(L,5)?yellow:shade(L,5));return 0;
}
const char *label(lua_State *L,int i){
    const char *s=luaL_tolstring(L,i,nullptr);
    size_t n=strlen(s);
    if(n>64)luaL_error(L,"Text is longer than 64 characters");
    for(;*s;s++)if((unsigned char)*s<32||(unsigned char)*s>126)
        luaL_error(L,"text() has plain ASCII only. Bake other characters into an image");
    return s-n;
}
int text(lua_State *L){
    auto &d=canvas(L);
    float x=real(L,2),y=real(L,3),size=std::clamp(real(L,4),6.f,300.f);auto c=shade(L,5);
    const char *align=luaL_optstring(L,6,"center");
    const char *s=label(L,1);
    float w=Canvas::width(s,size)*.5f;
    d.text(s,*align=='l'?x+w:*align=='r'?x-w:x,y,size,c,2000);
    return 0;
}
int textwidth(lua_State *L){
    float size=real(L,2);lua_pushinteger(L,lroundf(Canvas::width(label(L,1),size)));return 1;
}
const Entry &picture(lua_State *L,int i){
    auto &v=vm(L);const char *name=luaL_checkstring(L,i);
    for(uint32_t k=0;k<v.count;k++)
        if(v.entries[k].kind!=Source&&!strcmp(v.entries[k].name,name))return v.entries[k];
    luaL_error(L,"No image named '%s' in assets/",name);
    return v.entries[0];
}
inline void put(Color *out,Color c,int t){
    if(t>=250)*out=c;else if(t>4)*out=mix(*out,c,t);
}
// Narrow [lo,hi) to the steps where from+i*step stays inside [0,size).
void within(int &lo,int &hi,int64_t from,int step,int size){
    int64_t end=int64_t(size)<<16;
    if(!step){if(from<0||from>=end)hi=lo;return;}
    int64_t a=step>0?-from:from-end+1,b=step>0?end-1-from:from,s=std::abs(step);
    auto down=[](int64_t n,int64_t d){return n>=0?n/d:-((-n+d-1)/d);};
    lo=std::max<int64_t>(lo,-down(-a,s));hi=std::min<int64_t>(hi,down(b,s)+1);
}
// Centered on x,y. The inverse map walks the destination box, so scaling
// down skips source pixels and scaling up repeats them.
void blit(Canvas &d,const uint8_t *base,const Entry &e,int sx,int sy,int sw,int sh,
          float x,float y,float sxs,float sys,float angle,int opacity){
    sx=std::clamp(sx,0,(int)e.w);sy=std::clamp(sy,0,(int)e.h);
    sw=std::min(sw,e.w-sx);sh=std::min(sh,e.h-sy);
    if(sw<=0||sh<=0||fabsf(sxs)<.004f||fabsf(sys)<.004f||opacity<=0)return;
    auto color=reinterpret_cast<const Color*>(base+e.offset);
    auto cover=e.kind==Cutout?base+e.offset+2*e.w*e.h:nullptr;
    if(angle==0&&sxs==1&&sys==1){
        int left=lroundf(x-sw*.5f),top=lroundf(y-sh*.5f);
        int i0=std::max(0,-left),i1=std::min(sw,W-left);
        if(i1<=i0)return;
        for(int j=std::max(0,-top);j<std::min(sh,W-top);j++){
            int at=(sy+j)*e.w+sx+i0,n=i1-i0;
            Color *out=d.px+(top+j)*W+left+i0;
            if(!cover&&opacity>=256){memcpy(out,color+at,n*2);d.touched+=n/4;continue;}
            d.touched+=n;
            for(int i=0;i<n;i++,at++)put(out+i,color[at],(cover?cover[at]:255)*opacity>>8);
        }
        return;
    }
    float co=cosf(angle),si=sinf(angle),hw=fabsf(sw*sxs)/2,hh=fabsf(sh*sys)/2;
    float bw=fabsf(co)*hw+fabsf(si)*hh,bh=fabsf(si)*hw+fabsf(co)*hh;
    int x0=std::max(0,(int)floorf(x-bw)),x1=std::min(W,(int)ceilf(x+bw));
    int y0=std::max(0,(int)floorf(y-bh)),y1=std::min(W,(int)ceilf(y+bh));
    if(x1<=x0||y1<=y0)return;
    // Each pixel blends its four nearest neighbors, and beyond the edge counts as clear.
    int du=co/sxs*65536,dv=-si/sys*65536;
    float ox=x0+.5f-x;
    color+=sy*e.w+sx;if(cover)cover+=sy*e.w+sx;
    for(int j=y0;j<y1;j++){
        float oy=j+.5f-y;
        int u=((ox*co+oy*si)/sxs+sw*.5f+.5f)*65536,v=((-ox*si+oy*co)/sys+sh*.5f+.5f)*65536;
        int lo=0,hi=x1-x0;
        within(lo,hi,u,du,sw+1);within(lo,hi,v,dv,sh+1);
        if(hi<=lo)continue;
        d.touched+=4*(hi-lo);
        u+=lo*du;v+=lo*dv;
        Color *out=d.px+j*W+x0+lo,*end=out+hi-lo;
        for(;out<end;out++,u+=du,v+=dv){
            int cx=(u>>16)-1,cy=(v>>16)-1,at=cy*e.w+cx,t=256,east=1,south=e.w;
            unsigned h=(u>>11)&31,k=(v>>11)&31,both=(h*k+16)>>5;
            unsigned wp=32-h-k+both,wq=h-both,wm=k-both;
            if(unsigned(cx)<unsigned(sw-1)&&unsigned(cy)<unsigned(sh-1)){
                if(cover){
                    const uint8_t *c=cover+at;
                    int p=c[0],q=c[1],m=c[south],n=c[south+1];
                    if(!(p|q|m|n))continue;
                    if((p&q&m&n)!=255)t=(p*wp+q*wq+m*wm+n*both)>>5;
                }
            }else{
                auto see=[&](int x,int y){return x<0||y<0||x>=sw||y>=sh?0:cover?int(cover[y*e.w+x]):255;};
                t=(see(cx,cy)*wp+see(cx+1,cy)*wq+see(cx,cy+1)*wm+see(cx+1,cy+1)*both)>>5;
                if(!t)continue;
                // Stay inside the image, so its border does not pull in other colors.
                if(cx<0){at++;east=0;}else if(cx+1>=sw)east=0;
                if(cy<0){at+=e.w;south=0;}else if(cy+1>=sh)south=0;
            }
            const Color *c=color+at;
            unsigned p=c[0],q=c[east],m=c[south],n=c[south+east];
            if(p!=q||m!=n||p!=m){
                auto wide=[](unsigned c){return (c|c<<16)&0x07e0f81f;};
                p=((wide(p)*wp+wide(q)*wq+wide(m)*wm+wide(n)*both+0x02008010)>>5)&0x07e0f81f;
                p|=p>>16;
            }
            if(opacity<256)t=t*opacity>>8;
            if(t>=250)*out=p;else if(t>4)*out=mix(*out,p,t);
        }
    }
}
int image(lua_State *L){
    auto &e=picture(L,1);
    auto &d=canvas(L,e.kind==Opaque&&e.w>=W&&e.h>=W&&lua_gettop(L)==3&&real(L,2)==C&&real(L,3)==C);
    float scale=luaL_optnumber(L,4,1),angle=luaL_optnumber(L,5,0)*pi/180,stretch=luaL_optnumber(L,6,scale);
    blit(d,vm(L).data,e,0,0,e.w,e.h,real(L,2),real(L,3),scale,stretch,angle,d.alpha);
    return 0;
}
int part(lua_State *L){
    auto &d=canvas(L);auto &e=picture(L,1);
    float scale=luaL_optnumber(L,8,1),angle=luaL_optnumber(L,9,0)*pi/180,stretch=luaL_optnumber(L,10,scale);
    blit(d,vm(L).data,e,arg(L,2),arg(L,3),arg(L,4),arg(L,5),real(L,6),real(L,7),scale,stretch,angle,d.alpha);
    return 0;
}
int imagesize(lua_State *L){auto &e=picture(L,1);lua_pushinteger(L,e.w);lua_pushinteger(L,e.h);return 2;}
int tilt(lua_State *L){
    auto &v=vm(L);v.uses|=AF_USES_TILT;
    lua_pushnumber(L,v.gx);lua_pushnumber(L,v.gy);lua_pushnumber(L,v.gz);return 3;
}
// Howard Hinnant's civil-from-days algorithm (public domain).
int now(lua_State *L){
    int64_t s=vm(L).clock;bool synced=s>0;if(!synced)s=946728000;
    int day=s/86400,rem=s%86400;
    int z=day+719468,era=z/146097,doe=z-era*146097,yoe=(doe-doe/1460+doe/36524-doe/146096)/365;
    int doy=doe-(365*yoe+yoe/4-yoe/100),mp=(5*doy+2)/153,d=doy-(153*mp+2)/5+1,m=mp<10?mp+3:mp-9;
    int y=yoe+era*400+(m<=2);
    lua_createtable(L,0,9);
    auto set=[&](const char *k,int n){lua_pushinteger(L,n);lua_setfield(L,-2,k);};
    set("year",y);set("month",m);set("day",d);set("hour",rem/3600);set("min",rem/60%60);set("sec",rem%60);
    set("weekday",(day+4)%7+1);set("days",day);
    lua_pushboolean(L,synced);lua_setfield(L,-2,"synced");
    return 1;
}
Slot *slot(FlashVM &v,const char *key,bool create){
    Slot *open=nullptr;
    for(auto &s:v.slots){
        if(s.type&&!strcmp(s.key,key))return &s;
        if(!s.type&&!open)open=&s;
    }
    return create?open:nullptr;
}
int save(lua_State *L){
    auto &v=vm(L);const char *key=luaL_checkstring(L,1);
    if(!*key||strlen(key)>23)return luaL_error(L,"save key must be 1 to 23 characters");
    Slot next{};strcpy(next.key,key);
    switch(lua_type(L,2)){
        case LUA_TNIL:case LUA_TNONE:break;
        case LUA_TBOOLEAN:next.type=1;next.number=lua_toboolean(L,2);break;
        case LUA_TNUMBER:next.type=lua_isinteger(L,2)?2:3;
            if(next.type==2){int n=lua_tointeger(L,2);memcpy(&next.number,&n,4);}else next.number=lua_tonumber(L,2);break;
        case LUA_TSTRING:{size_t n;const char *s=lua_tolstring(L,2,&n);
            if(n>63||strlen(s)!=n)return luaL_error(L,"Saved text must be under 64 characters");
            next.type=4;strcpy(next.text,s);break;}
        default:return luaL_error(L,"save takes a number, text, true/false or nil");
    }
    auto s=slot(v,key,next.type);
    if(!s)return next.type?luaL_error(L,"Only %d saved values fit",saveSlots):0;
    if(memcmp(s,&next,sizeof next)){*s=next;v.dirty=true;}
    return 0;
}
int loadValue(lua_State *L){
    auto s=slot(vm(L),luaL_checkstring(L,1),false);
    if(!s){lua_settop(L,2);return 1;}
    if(s->type==1)lua_pushboolean(L,s->number!=0);
    else if(s->type==2){int n;memcpy(&n,&s->number,4);lua_pushinteger(L,n);}
    else if(s->type==3)lua_pushnumber(L,s->number);
    else lua_pushstring(L,s->text);
    return 1;
}
int setup(lua_State *L){
    auto &v=vm(L);auto &e=v.entries[0];
    luaL_requiref(L,"_G",luaopen_base,1);lua_pop(L,1);
    // No OS, modules, protected calls, metatables, bytecode, files or
    // coroutines, so a program cannot catch or outrun the watchdog.
    for(const char *s:{"collectgarbage","dofile","loadfile","load","print","warn","pcall","xpcall","setmetatable","getmetatable","_G"}){
        lua_pushnil(L);lua_setglobal(L,s);
    }
    luaL_requiref(L,"math",luaopen_math,1);
    lua_getfield(L,-1,"randomseed");lua_pushinteger(L,(int)v.seed);lua_call(L,1,0);
    lua_pop(L,1);
    luaL_requiref(L,"table",luaopen_table,1);
    for(const char *s:{"move","pack"}){lua_pushnil(L);lua_setfield(L,-2,s);}
    lua_pop(L,1);
    luaL_requiref(L,"string",luaopen_string,1);
    for(const char *s:{"dump","find","gmatch","gsub","match","pack","packsize","unpack"}){
        lua_pushnil(L);lua_setfield(L,-2,s);
    }
    lua_pop(L,1);
    const luaL_Reg api[]={{"clear",clear},{"gradient",gradient},{"alpha",alpha},{"circle",circle},{"oval",oval},
        {"rect",rect},{"line",line},{"arc",arc},{"polygon",polygon},{"blob",blob},{"curve",curve},{"burst",burst},{"text",text},{"textwidth",textwidth},
        {"image",image},{"imagepart",part},{"imagesize",imagesize},{"tilt",tilt},{"now",now},
        {"save",save},{"load",loadValue},{nullptr,nullptr}};
    lua_pushglobaltable(L);luaL_setfuncs(L,api,0);lua_pop(L,1);
    if(luaL_loadbufferx(L,(const char*)v.data+e.offset,e.size,"@main.lua","t"))return lua_error(L);
    lua_call(L,0,0);
    for(auto name:callbacks)lua_getglobal(L,name);
    if(!lua_isfunction(L,-Callbacks))return luaL_error(L,"main.lua must define function draw(t,dt)");
    if(lua_isfunction(L,-1))v.uses|=AF_USES_SHAKE;
    return Callbacks;
}
bool run(FlashVM *v,int args,int out,int budget){
    lua_State *L=v->state;
    v->cycles=v->budget=budget;v->calls=0;
    if(lua_pcall(L,args,out,0)==LUA_OK)return true;
    const char *msg=lua_type(L,-1)==LUA_TSTRING?lua_tostring(L,-1):nullptr;
    snprintf(v->error,sizeof v->error,"%s",msg?msg:"The program failed");
    return false;
}
void call(FlashVM *v,Callback which,int x,int y,int args=2){
    if(!v||*v->error||!lua_isfunction(v->state,which+1))return;
    lua_pushvalue(v->state,which+1);
    if(args){lua_pushinteger(v->state,x);lua_pushinteger(v->state,y);}
    run(v,args,0,frameSteps);
}
const char *inspect(FlashVM &v,size_t size){
    if(size<48||memcmp(v.data,"AFB1",4))return "This is not an Askflash program";
    memcpy(&v.count,v.data+4,4);
    if(!v.count||v.count>65||size<8+v.count*sizeof(Entry))return "The program file is damaged";
    v.entries=reinterpret_cast<const Entry*>(v.data+8);
    for(uint32_t i=0;i<v.count;i++){
        auto &e=v.entries[i];
        size_t need=e.kind==Source?e.size:size_t(e.w)*e.h*(e.kind==Cutout?3:2);
        if((e.kind==Source)!=(i==0)||e.kind>Opaque||need!=e.size||e.offset>size||size-e.offset<e.size
           ||e.offset%4||e.name[23]||(i&&(!e.w||!e.h||e.w>2048||e.h>2048)))return "The program file is damaged";
    }
    return v.entries[0].size>sourceLimit?"main.lua is larger than 64 KB":nullptr;
}
}
FlashVM *af_open(const void *data,size_t size,uint32_t seed){
    auto mem=grow(nullptr,sizeof(FlashVM));
    if(!mem)return nullptr;
    auto v=new(mem) FlashVM;
    v->data=static_cast<const uint8_t*>(data);
    if(auto problem=inspect(*v,size)){strcpy(v->error,problem);return v;}
    auto L=v->state=lua_newstate(allocate,v);
    if(!L){strcpy(v->error,"Not enough memory");return v;}
    *static_cast<FlashVM**>(lua_getextraspace(L))=v;
    v->seed=seed;
    lua_sethook(L,limit,LUA_MASKCOUNT,hookStep);
    return v;
}
const char *af_error(FlashVM *v){return v?v->error:"Not enough memory";}
int af_draw(FlashVM *v,uint16_t *px,double t){
    if(*af_error(v)||!px)return 0;
    auto L=v->state;
    // main.lua first runs here, once saved values and the clock are in place.
    if(!lua_gettop(L)){
        lua_pushcfunction(L,setup);
        if(!run(v,0,Callbacks,setupSteps))return 0;
    }
    v->canvas=Canvas{px};v->blank=true;
    lua_pushvalue(L,Draw+1);lua_pushnumber(L,t);lua_pushnumber(L,std::clamp(t-v->previous,0.,0.25));
    v->previous=t;
    bool ok=run(v,2,0,frameSteps);
    if(v->blank)v->canvas.clear(0);
    v->canvas.px=nullptr;
    return ok;
}
void af_press(FlashVM *v,int x,int y){call(v,Press,x,y);}
void af_drag(FlashVM *v,int x,int y){call(v,Drag,x,y);}
void af_release(FlashVM *v,int x,int y,int tapped){call(v,Release,x,y);if(tapped)call(v,Tap,x,y);}
void af_shake(FlashVM *v){call(v,Shake,0,0,0);}
void af_tilt(FlashVM *v,float x,float y,float z){if(v){v->gx=x;v->gy=y;v->gz=z;}}
void af_clock(FlashVM *v,int64_t local){if(v)v->clock=local;}
int af_dirty(FlashVM *v){return v&&v->dirty;}
size_t af_saved(FlashVM *v,uint8_t *out){
    size_t n=0;v->dirty=false;
    for(auto &s:v->slots){
        if(!s.type)continue;
        size_t key=strlen(s.key)+1,body=s.type==4?strlen(s.text)+1:4;
        if(n+1+key+body>AF_SAVE_MAX)break;
        out[n++]=s.type;memcpy(out+n,s.key,key);n+=key;
        memcpy(out+n,s.type==4?(void*)s.text:(void*)&s.number,body);n+=body;
    }
    return n;
}
void af_restore(FlashVM *v,const uint8_t *p,size_t size){
    if(!v)return;
    auto end=p+size;
    for(auto &s:v->slots){
        if(p>=end)break;
        Slot next{};next.type=*p++;
        size_t key=strnlen((const char*)p,end-p);
        if(next.type<1||next.type>4||key<1||key>23||p+key>=end)break;
        memcpy(next.key,p,key);p+=key+1;
        size_t body=next.type==4?strnlen((const char*)p,end-p)+1:4;
        if(p+body>end||body>64)break;
        memcpy(next.type==4?(void*)next.text:(void*)&next.number,p,body);p+=body;
        s=next;
    }
}
void af_cost(FlashVM *v,int *instructions,int *pixels,int *memory){
    *instructions=v->budget-v->cycles;*pixels=v->canvas.touched;*memory=v->used;
}
int af_uses(FlashVM *v){return v?v->uses:0;}
void af_destroy(FlashVM *v){if(v){if(v->state)lua_close(v->state);v->~FlashVM();free(v);}}
