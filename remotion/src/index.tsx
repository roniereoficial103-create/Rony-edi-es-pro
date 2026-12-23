import React from 'react';
import '@fontsource/jost/500.css';
import '@fontsource/bodoni-moda/700-italic.css';
import {AbsoluteFill, Composition, registerRoot, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
type Props={style?:'editorial'|'depth'|'orbit'|'phone'|'cards'|'cinematic';headline:string;accent:string;seconds:number;mode:'overlay'|'fullscreen'};
const Motion:React.FC<Props>=({headline,accent,mode,style='editorial'})=>{
 const f=useCurrentFrame(); const {fps,durationInFrames}=useVideoConfig();
 const enter=spring({frame:f,fps,config:{damping:20,stiffness:110}});
 const exit=interpolate(f,[durationInFrames-12,durationInFrames-1],[1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 if(style==='phone'||style==='cards'||style==='cinematic'){
 const phase=f/Math.max(1,durationInFrames-1);
 const sweep=interpolate(phase,[0,.25,.75,1],[-120,0,0,120]);
 return <AbsoluteFill style={{background:mode==='fullscreen'?'#101214':undefined,alignItems:'center',justifyContent:'center',perspective:2400,overflow:'hidden',opacity:exit}}>
 {style==='cinematic'?<><div style={{position:'absolute',inset:0,background:'linear-gradient(115deg, transparent 30%, '+accent+' 49%, transparent 68%)',transform:'translateX('+sweep+'%)',opacity:.35}}/><div style={{fontFamily:'Jost',fontSize:155,color:'white',textAlign:'center',maxWidth:1700,filter:'blur('+((1-enter)*18)+'px)',transform:'scale('+(.88+.12*enter)+')'}}>{headline}</div></>:style==='phone'?<div style={{width:900,height:1800,borderRadius:130,background:'#25282e',border:'24px solid #a6a8ae',boxShadow:'35px 25px 0 #51535a, 0 80px 150px #0009',transform:'translateY('+((1-enter)*350)+'px) rotateY('+(-30+phase*45)+'deg) rotateX(8deg)',padding:48,overflow:'hidden'}}>
 <div style={{height:'100%',borderRadius:80,background:'linear-gradient(150deg,#fff,#dedee8)',padding:65,color:'#171820',fontFamily:'Jost'}}><div style={{width:240,height:55,borderRadius:40,background:'#171820',margin:'0 auto 160px'}}/><div style={{fontSize:100,lineHeight:1.1,overflowWrap:'anywhere'}}>{headline}</div>{[0,1,2].map(i=><div key={i} style={{height:180,marginTop:45,borderRadius:40,background:i===0?accent:'#fff',boxShadow:'0 12px 35px #0002',transform:'translateY('+((1-enter)*(i+1)*50)+'px)'}}/>)}</div></div>:<div style={{width:1550,height:1450,position:'relative',transformStyle:'preserve-3d',transform:'rotateY('+(-18+phase*24)+'deg) rotateX(8deg)'}}>
 {[0,1,2].map(i=>{const s=spring({frame:Math.max(0,f-i*5),fps,config:{damping:22}});return <div key={i} style={{position:'absolute',left:100+i*100,top:100+i*260,width:1250,height:530,borderRadius:70,background:i===2?'#f6f6f8':'#25282e',boxShadow:'0 35px 90px #0007',transform:'translate3d('+((1-s)*500)+'px,0,'+(i*130)+'px)',opacity:Math.min(1,s),padding:85,color:i===2?'#151719':'white',fontFamily:'Jost',fontSize:110,overflowWrap:'anywhere'}}><div style={{width:160,height:18,background:accent,marginBottom:55}}/>{i===2?headline:''}</div>})}</div>}
 </AbsoluteFill>;
 }
 if(style!=='editorial') return <AbsoluteFill style={{background:mode==='fullscreen'?'#101214':undefined,justifyContent:'center',alignItems:'center',perspective:1800,opacity:exit}}>
 <div style={{position:'relative',width:1500,height:1100,transformStyle:'preserve-3d',transform:'rotateY('+((1-enter)*-28+Math.sin(f/fps)*4)+'deg) rotateX(8deg)'}}>
 {style==='depth'?[0,1,2].map(i=><div key={i} style={{position:'absolute',inset:100,border:'4px solid '+accent,borderRadius:70,background:'#15191d',transform:'translate3d('+((i-1)*120*enter)+'px,'+((i-1)*80*enter)+'px,'+(i*95)+'px)',opacity:Math.min(1,enter),boxShadow:'0 30px 80px #0005'}}/>):[0,1,2].map(i=><div key={i} style={{position:'absolute',inset:80+i*85,border:'5px solid '+accent,borderRadius:'50%',transform:'rotateX('+(35+i*25)+'deg) rotateZ('+(f*.7+i*45)+'deg)',opacity:.55*enter}}/>)}
 <div style={{position:'absolute',inset:170,display:'flex',alignItems:'center',justifyContent:'center',textAlign:'center',transform:'translateZ(310px)',fontFamily:'Jost',fontSize:130,color:'white',overflowWrap:'anywhere',textShadow:'0 6px 25px black'}}>{headline}</div>
 </div></AbsoluteFill>;
 return <AbsoluteFill style={{background:mode==='fullscreen'?'#101214':undefined,justifyContent:'center',padding:150,overflow:'hidden',perspective:1600,opacity:exit}}>
 <div style={{transform:'translateY('+((1-enter)*180)+'px) rotateX('+((1-enter)*22)+'deg)',opacity:Math.min(1,enter),fontFamily:'Arial, sans-serif',fontWeight:800,fontSize:176,lineHeight:1.04,color:'#fff',overflowWrap:'anywhere',textShadow:'0 8px 35px #0008'}}>
 <div style={{width:260*enter,height:18,background:accent,marginBottom:55}}/>{headline}</div>
 </AbsoluteFill>;
};
const defaults:Props={headline:'Ideias em movimento',accent:'#B7F43A',seconds:3,mode:'overlay'};
type CaptionProps={groups:{start:number;end:number;words:{text:string;start:number}[]}[];seconds:number};
const Captions:React.FC<CaptionProps>=({groups})=>{
 const f=useCurrentFrame();const {fps}=useVideoConfig();const t=f/fps;
 const g=groups.find(x=>x.start<=t&&t<x.end);
 if(!g)return null;
 const emphasis=g.words.reduce((best,w,i)=>w.text.length>g.words[best].text.length?i:best,0);
 const a=interpolate(t-g.start,[0,.12],[0,1],{extrapolateRight:'clamp'});
 return <AbsoluteFill style={{justifyContent:'flex-start',alignItems:'center',paddingTop:2650,paddingLeft:180,paddingRight:180}}><div style={{textAlign:'center',fontFamily:'Jost',fontSize:100,fontWeight:500,color:'white',textShadow:'0 4px 20px black',opacity:a,transform:'translateY('+((1-a)*35)+'px)'}}>{g.words.map((w,i)=><span key={i} style={{color:t>=w.start?(i===emphasis?'#E6EFAC':'white'):'#bbbbbb',fontFamily:i===emphasis?'Bodoni Moda':'Jost',fontStyle:i===emphasis?'italic':'normal',fontWeight:i===emphasis?700:500,fontSize:i===emphasis?140:100}}>{w.text}{' '}</span>)}</div></AbsoluteFill>;
};
const Root=()=> <><Composition id="Motion" component={Motion} width={2160} height={3840} fps={30} durationInFrames={90} defaultProps={defaults} calculateMetadata={({props})=>({durationInFrames:Math.max(30,Math.round(props.seconds*30))})}/><Composition id="Captions" component={Captions} width={2160} height={3840} fps={30} durationInFrames={90} defaultProps={{groups:[],seconds:3}} calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.round(props.seconds*30))})}/></>;
registerRoot(Root);
