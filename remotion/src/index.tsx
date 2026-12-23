import React from 'react';
import {AbsoluteFill, Composition, registerRoot, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
type Props={headline:string;accent:string;seconds:number;mode:'overlay'|'fullscreen'};
const Motion:React.FC<Props>=({headline,accent,mode})=>{
 const f=useCurrentFrame(); const {fps,durationInFrames}=useVideoConfig();
 const enter=spring({frame:f,fps,config:{damping:20,stiffness:110}});
 const exit=interpolate(f,[durationInFrames-12,durationInFrames-1],[1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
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
 const a=interpolate(t-g.start,[0,.12],[0,1],{extrapolateRight:'clamp'});
 return <AbsoluteFill style={{justifyContent:'flex-start',alignItems:'center',paddingTop:2650,paddingLeft:180,paddingRight:180}}><div style={{textAlign:'center',fontFamily:'Arial',fontSize:100,fontWeight:600,color:'white',textShadow:'0 4px 20px black',opacity:a,transform:'translateY('+((1-a)*35)+'px)'}}>{g.words.map((w,i)=><span key={i} style={{color:t>=w.start?'white':'#bbbbbb'}}>{w.text}{' '}</span>)}</div></AbsoluteFill>;
};
const Root=()=> <><Composition id="Motion" component={Motion} width={2160} height={3840} fps={30} durationInFrames={90} defaultProps={defaults} calculateMetadata={({props})=>({durationInFrames:Math.max(30,Math.round(props.seconds*30))})}/><Composition id="Captions" component={Captions} width={2160} height={3840} fps={30} durationInFrames={90} defaultProps={{groups:[],seconds:3}} calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.round(props.seconds*30))})}/></>;
registerRoot(Root);
