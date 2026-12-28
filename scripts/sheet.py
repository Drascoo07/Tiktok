import sys
from PIL import Image
out,*fs=sys.argv[1:]
im=[Image.open(f).convert('RGB') for f in fs];h=min(i.height for i in im);im=[i.resize((round(i.width*h/i.height),h),Image.LANCZOS) for i in im]
s=Image.new('RGB',(sum(i.width for i in im)+8*(len(im)-1),h),(60,60,60));x=0
for i in im:s.paste(i,(x,0));x+=i.width+8
s.save(out)
