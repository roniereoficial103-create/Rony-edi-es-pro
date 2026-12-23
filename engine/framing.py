"""Recommend crop only when every detected face fits; otherwise preserve full frame."""
def recommend(width,height,boxes,target_width=720,target_height=1280):
    if min(width,height,target_width,target_height)<=0: raise ValueError("Invalid dimensions")
    crop=int(height*target_width/target_height)//2*2
    if crop<2 or crop>=width or not boxes: return {"mode":"fit"}
    margin=round(crop*.12)
    left=min(b[0] for b in boxes)-margin
    right=max(b[0]+b[2] for b in boxes)+margin
    if right-left>crop: return {"mode":"fit"}
    x=max(0,min(width-crop,round((left+right-crop)/2)))
    if x>left or x+crop<right: return {"mode":"fit"}
    return {"mode":"crop","x":x,"width":crop,"height":height}

def analyze(source):
    import cv2
    cap=cv2.VideoCapture(str(source))
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
    boxes=[]
    try:
        w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or fps<=0: raise ValueError("Invalid video")
        i=0; samples=0; misses=0
        while True:
            ok,frame=cap.read()
            if not ok: break
            i+=1
            if (i-1)%max(1,round(fps/2)): continue
            samples+=1
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            found=detector.detectMultiScale(gray,1.1,5,minSize=(30,30))
            if len(found)==0: misses+=1
            boxes.extend(tuple(map(int,b)) for b in found)
        result=recommend(w,h,boxes) if samples and not misses else {"mode":"fit"}
        return {**result,"samples":samples,"misses":misses,"review_required":True}
    finally:
        cap.release()
