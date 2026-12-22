#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iterator>
#include <initializer_list>
#include "font.inc"

using Color=uint16_t;
constexpr int W=466, C=W/2;
constexpr float pi=3.14159265f, tau=2*pi;
constexpr Color rgb(unsigned c){return ((c>>8)&0xf800)|((c>>5)&0x7e0)|((c>>3)&31);}
constexpr Color ink=rgb(0x0b0b0b), white=0xffff, yellow=rgb(0xffd60a), blue=rgb(0x2f66ff),
    red=rgb(0xff4b2b), pink=rgb(0xffc2d6), sky=rgb(0x9ad7ff), orange=rgb(0xff7a1a);
inline float unit(float x){return std::clamp(x,0.f,1.f);}
inline float ease(float x){x=unit(x);return x*x*(3-2*x);}
// Red and blue are moved 16 bits apart so their fractions cannot meet.
inline Color mix(Color a,Color b,int t){
    unsigned s=256-t;
    unsigned rb=((((a&0xf800u)<<5)|(a&31))*s+(((b&0xf800u)<<5)|(b&31))*t+0x800080)>>8;
    return (rb>>5&0xf800)|(rb&31)|(((a&0x7e0u)*s+(b&0x7e0u)*t+0x1000)>>8&0x7e0);
}
struct Pt{float x,y;};
inline Pt polar(float x,float y,float a,float r){return {x+r*cosf(a),y+r*sinf(a)};}

// Scratch for one shape at a time. Drawing happens on one thread.
constexpr int maxPoints=400;
struct Edge{float x,slope,top,bottom;int dir;};
inline Pt pen[maxPoints];
inline Pt spine[maxPoints/2];
inline Edge edges[maxPoints];
inline uint16_t crossing[maxPoints];
inline float cells[W+2];              // How much coverage changes at each column of a row.
inline uint32_t marks[(W+2+31)/32];   // Which of those columns are in use,
inline int firstMark=W, lastMark=0;   // and between which words.

// Coordinates are edges, not pixel centers: (233,233) is the exact middle and
// a circle of radius 233 touches the glass all around. Edges are smoothed by
// the exact area they cover, so shapes can sit and move between pixels.
struct Canvas {
    Color *px;
    int alpha=256;    // Opacity of everything drawn after it is set.
    int touched=0;    // Work done, in pixels, for the frame cost estimate.
    void clear(Color c){std::fill_n(px,W*W,c);touched+=W*W/4;}
    void span(int x,int y,int end,Color c){
        if(unsigned(y)>=W)return;
        x=std::max(x,0);end=std::min(end,W);
        if(end>x)run(px+y*W,x,end,alpha,c);
    }
    void run(Color *row,int x,int end,int t,Color c){
        touched+=(end-x)*(t>=254?4:5)/8;
        if(t>=254)std::fill(row+x,row+end,c);
        else if(t>1)for(Color *p=row+x,*e=row+end;p<e;p++)*p=mix(*p,c,t);
    }
    static void cell(int i,float d){cells[i]+=d;marks[i>>5]|=1u<<(i&31);}
    // One edge crossing one row from a to b, covering d of its height.
    static void cross(float a,float b,float d){
        a=std::clamp(a,0.f,float(W));b=std::clamp(b,0.f,float(W));
        if(a>b)std::swap(a,b);
        int i=int(a);
        firstMark=std::min(firstMark,i>>5);
        if(b<=i+1){
            float m=d*((a+b)*.5f-i);cell(i,d-m);cell(i+1,m);
            lastMark=std::max(lastMark,(i+1)>>5);return;
        }
        int j=int(b);if(j<b)j++;
        lastMark=std::max(lastMark,j>>5);
        float s=1/(b-a),f=a-i,g=b-j+1,first=.5f*s*(1-f)*(1-f),last=.5f*s*g*g;
        cell(i,d*first);
        if(j==i+2)cell(i+1,d*(1-first-last));
        else{
            float one=s*(1.5f-f);
            cell(i+1,d*(one-first));
            for(int k=i+2;k<j-1;k++)cell(k,d*s);
            cell(j-1,d*(1-one-(j-i-3)*s-last));
        }
        cell(j,d*last);
    }
    void settle(int y,Color c){
        float sum=0;int from=0;Color *row=px+y*W;
        touched+=28;
        auto upTo=[&](int end){
            end=std::min(end,W);
            int t=int(std::min(fabsf(sum),1.f)*alpha+.5f);
            if(end>from&&t>1)run(row,from,end,t,c);
            from=end;
        };
        for(int w=firstMark;w<=lastMark;w++){
            for(uint32_t m=marks[w];m;m&=m-1){
                int i=w*32+__builtin_ctz(m);
                upTo(i);sum+=cells[i];cells[i]=0;
            }
            marks[w]=0;
        }
        upTo(W);
        firstMark=W;lastMark=0;
    }
    // Fills one closed outline. Parts that overlap themselves stay solid.
    void poly(const Pt *p,int n,Color c){
        if(n<3||n>maxPoints)return;
        int m=0,count=0,next=0;
        for(int i=0,j=n-1;i<n;j=i++){
            Pt a=p[j],b=p[i];int dir=1;
            if(a.y>b.y){std::swap(a,b);dir=-1;}
            if(b.y<=0||a.y>=W||b.y-a.y<1e-4f)continue;
            float slope=(b.x-a.x)/(b.y-a.y);
            if(a.y<0){a.x-=a.y*slope;a.y=0;}
            edges[m++]={a.x,slope,a.y,std::min(b.y,float(W)),dir};
        }
        if(!m)return;
        auto higher=[](const Edge &a,const Edge &b){return a.top<b.top;};
        if(m>24)std::sort(edges,edges+m,higher);
        else for(int i=1;i<m;i++)for(int k=i;k&&higher(edges[k],edges[k-1]);k--)std::swap(edges[k],edges[k-1]);
        for(int y=int(edges[0].top);y<W&&(count||next<m);y++){
            while(next<m&&edges[next].top<y+1)crossing[count++]=next++;
            for(int k=0;k<count;){
                auto &e=edges[crossing[k]];
                float h=std::min(e.bottom,y+1.f)-std::max(e.top,float(y)),x=e.x+e.slope*h;
                cross(e.x,x,h*e.dir);e.x=x;
                if(e.bottom<=y+1)crossing[k]=crossing[--count];else k++;
            }
            settle(y,c);
        }
    }
    void poly(std::initializer_list<Pt> pts,Color c){poly(pts.begin(),pts.size(),c);}
    // Adds a curve to the outline in pen. Enough points to stay within a tenth of a pixel.
    static int curve(int n,float x,float y,float rx,float ry,float from,float by){
        int k=bends(std::max(rx,ry),by);
        float c=cosf(by/k),s=sinf(by/k),u=cosf(from),v=sinf(from);
        for(int i=0;i<=k&&n<maxPoints;i++){
            pen[n++]={x+rx*u,y+ry*v};
            float w=u*c-v*s;v=v*c+u*s;u=w;
        }
        return n;
    }
    void rect(float x,float y,float w,float h,Color c,float corner=0){
        if(w<=0||h<=0)return;
        float r=std::min({corner,w/2,h/2}),e=x+w,f=y+h;
        if(r>=.5f){
            int n=curve(0,e-r,y+r,r,r,-pi/2,pi/2);
            n=curve(n,e-r,f-r,r,r,0,pi/2);n=curve(n,x+r,f-r,r,r,pi/2,pi/2);
            poly(pen,curve(n,x+r,y+r,r,r,pi,pi/2),c);
        }else if(x==floorf(x)&&y==floorf(y)&&e==floorf(e)&&f==floorf(f)){
            for(int i=std::max(int(y),0);i<std::min(int(f),W);i++)span(x,i,e,c);
        }else poly({{x,y},{e,y},{e,f},{x,f}},c);
    }
    static int bends(float r,float by){return std::clamp(int(fabsf(by)*(.95f*sqrtf(r)+1))+1,2,99);}
    // Walks both sides at once from top to bottom, which is quicker than an outline.
    void oval(float x,float y,float rx,float ry,Color c){
        if(rx<=0||ry<=0||x+rx<0||x-rx>W||y+ry<0||y-ry>W)return;
        rx+=.06f;ry+=.06f;
        int k=bends(std::max(rx,ry),pi),row=-1;
        float co=cosf(pi/k),si=sinf(pi/k),u=0,v=-1,half=0,top=y-ry;
        for(int i=0;i<k;i++){
            float w=u*co-v*si;v=v*co+u*si;u=w;
            float next=std::max(0.f,rx*u),end=y+ry*v,high=end-top;
            if(high>1e-5f&&end>0){
                float slope=(next-half)/high,t=std::max(top,0.f),at=half+slope*(t-top);
                for(int j=int(t);t<end&&j<W;j++){
                    if(j!=row){if(row>=0)settle(row,c);row=j;}
                    float b=std::min(end,j+1.f),to=at+slope*(b-t);
                    cross(x-at,x-to,b-t);cross(x+at,x+to,t-b);
                    t=b;at=to;
                }
            }
            half=next;top=end;
        }
        if(row>=0)settle(row,c);
    }
    void dot(float x,float y,float r,Color c){oval(x,y,r,r,c);}
    void line(float x,float y,float u,float v,float width,Color c){
        float r=width/2,a=x==u&&y==v?0:atan2f(v-y,u-x);
        poly(pen,curve(curve(0,u,v,r,r,a-pi/2,pi),x,y,r,r,a+pi/2,pi),c);
    }
    void arc(float x,float y,float radius,float start,float sweep,float width,Color c){
        float r=width/2,in=std::max(0.f,radius-r),end=start+sweep,half=sweep<0?-pi:pi;
        auto a=polar(x,y,start,radius),b=polar(x,y,end,radius);
        int n=curve(0,x,y,radius+r,radius+r,start,sweep);
        n=curve(n,b.x,b.y,r,r,end,half);
        n=curve(n,x,y,in,in,end,-sweep);
        poly(pen,curve(n,a.x,a.y,r,r,start+pi,half),c);
    }
    // A smooth curve through every point, closed or open, into out.
    static int smooth(const Pt *p,int n,bool closed,Pt *out,int limit){
        int parts=closed?n:n-1,count=0,most=std::max(1,(limit-1)/parts);
        auto at=[&](int i){return p[closed?(i+n)%n:std::clamp(i,0,n-1)];};
        for(int i=0;i<parts;i++){
            Pt a=at(i-1),b=at(i),c=at(i+1),d=at(i+2);
            float dx=c.x-b.x,dy=c.y-b.y;
            int k=std::min(most,2+int(sqrtf(sqrtf(dx*dx+dy*dy))*1.2f));
            for(int j=0;j<k;j++){
                float t=float(j)/k,t2=t*t,t3=t2*t;
                auto mid=[&](float a,float b,float c,float d){return .5f*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t2+(3*b-a-3*c+d)*t3);};
                out[count++]={mid(a.x,b.x,c.x,d.x),mid(a.y,b.y,c.y,d.y)};
            }
        }
        if(!closed)out[count++]=p[n-1];
        return count;
    }
    void blob(const Pt *p,int n,Color c){poly(pen,smooth(p,n,true,pen,maxPoints),c);}
    // A round-ended stroke along a smooth curve, from one width to another.
    void ribbon(const Pt *p,int n,float width,float tip,Color c){
        int m=smooth(p,n,false,spine,130),k=0;
        auto radius=[&](int i){return std::max(.4f,(width+(tip-width)*i/(m-1))/2);};
        auto heading=[&](int i){
            Pt a=spine[std::max(0,i-1)],b=spine[std::min(m-1,i+1)];
            return a.x==b.x&&a.y==b.y?0:atan2f(b.y-a.y,b.x-a.x);
        };
        for(int i=0;i<m;i++)pen[k++]=polar(spine[i].x,spine[i].y,heading(i)-pi/2,radius(i));
        k=curve(k,spine[m-1].x,spine[m-1].y,radius(m-1),radius(m-1),heading(m-1)-pi/2,pi);
        for(int i=m-1;i>=0;i--)pen[k++]=polar(spine[i].x,spine[i].y,heading(i)+pi/2,radius(i));
        k=std::min(k,maxPoints-33);
        poly(pen,curve(k,spine[0].x,spine[0].y,radius(0),radius(0),heading(0)+pi/2,pi),c);
    }
    void bam(float x,float y,float size,float angle=0,Color c=yellow){
        // Askflash's original nine-point mark from Logo.tsx.
        constexpr Pt logo[]={{57.4,4},{60.7,27.6},{75.6,26.5},{71.8,40.3},{91,49.5},
            {69.3,56.6},{72.5,70.1},{60.2,71},{54.3,92.6},{43,71.5},{28.9,78.5},
            {28.3,63.4},{9,60.7},{25,47.2},{16.5,35.3},{28.7,30.6},{28.3,10.9},{44.7,24.2}};
        float s=sinf(angle)*size/96,co=cosf(angle)*size/96;
        Pt p[18];
        for(int i=0;i<18;i++){
            float a=logo[i].x-49,b=logo[i].y-48;
            p[i]={x+co*a-s*b,y+s*a+co*b};
        }
        poly(p,18,c);
        for(int i=0,j=17;i<18;j=i++)line(p[i].x,p[i].y,p[j].x,p[j].y,size/16,c);
    }
    static float width(const char *str,float size){
        int adv=0;
        for(auto s=str;*s;s++){int i=*s-32;adv+=(offsets[i+1]-offsets[i])/72-10;}
        return adv*size/64;
    }
    // Horizontally centered. Y is the optical center of uppercase letters.
    // Small text averages the 64 px letters. Large text is smoothed, then sharpened.
    int text(const char *str,float x,float y,float size,Color c,int maxWidth=420){
        int adv=0;
        for(auto s=str;*s;s++){
            int i=*s-32;adv+=(offsets[i+1]-offsets[i])/72-10;
        }
        if(!adv)return 0;
        size=std::min(size,64.f*maxWidth/adv);
        float k=size/64,left=x-adv*k/2,top=y-30*k;
        int step=65536/k,n=std::clamp((step+65535)>>16,1,5),part=step/n,pen=0;
        int share=65536/n+1,sharp=std::min(k,3.f)*256;
        for(auto s=str;*s;s++){
            int i=*s-32,w=(offsets[i+1]-offsets[i])/72;
            auto glyph=glyphs+offsets[i];
            float gx=left+(pen-5)*k;
            pen+=w-10;
            int x0=std::max(0,int(floorf(gx))),x1=std::min(W,int(ceilf(gx+w*k)));
            int y0=std::max(0,int(floorf(top))),y1=std::min(W,int(ceilf(top+72*k)));
            if(x1<=x0||y1<=y0)continue;
            touched+=(x1-x0)*(y1-y0)/3;
            for(int j=y0;j<y1;j++){
                // Filter down the column first, then along the row.
                uint8_t row[80];
                int v=(j-top)/k*65536,lo=w,hi=-1;
                if(k>1){
                    int b=v+step/2-32768,f=(b>>8)&255;b>>=16;
                    static const uint8_t none[80]={};
                    auto one=b>=0&&b<72?glyph+b*w:none,two=b>=-1&&b<71?glyph+(b+1)*w:none;
                    for(int q=0;q<w;q++)if((row[q]=(one[q]*(256-f)+two[q]*f)>>8)){lo=std::min(lo,q);hi=q;}
                }else{
                    const uint8_t *lines[5];int m=0;
                    for(int r=0,b=v+part/2;r<n;r++,b+=part)if(unsigned(b)<72u<<16)lines[m++]=glyph+(b>>16)*w;
                    for(int q=0;q<w;q++){
                        int t=0;
                        for(int r=0;r<m;r++)t+=lines[r][q];
                        if((row[q]=t*share>>16)){lo=std::min(lo,q);hi=q;}
                    }
                }
                if(hi<0)continue;
                int from=std::max(x0,int(gx+(lo-1)*k)),to=std::min(x1,int(gx+(hi+2)*k)+1);
                int u=(from-gx)/k*65536;
                Color *out=px+j*W+from,*end=px+j*W+to;
                for(;out<end;out++,u+=step){
                    int t=0;
                    if(k>1){
                        int a=u+step/2-32768,f=(a>>8)&255;a>>=16;
                        int p=unsigned(a)<unsigned(w)?row[a]:0,q=unsigned(a+1)<unsigned(w)?row[a+1]:0;
                        if(!(p|q))continue;
                        t=std::clamp((((p*(256-f)+q*f)>>8)-128)*sharp/256+128,0,255);
                    }else{
                        for(int q=0,a=u+part/2;q<n;q++,a+=part)if(unsigned(a)<unsigned(w)<<16)t+=row[a>>16];
                        t=t*share>>16;
                    }
                    if(alpha<256)t=t*alpha>>8;
                    if(t>=253)*out=c;else if(t>2)*out=mix(*out,c,t);
                }
            }
        }
        return adv*k;
    }
};
