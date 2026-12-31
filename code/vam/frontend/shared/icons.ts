/** Line icons of the tools, drawn in a 24 by 24 box. */
export const icons:Record<string,string>={
 select:'M5 3l14 10-7 1-4 7Z',pan:'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3',
 zoom:'M16 16l6 6M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0M7 10h6M10 7v6',
 fit:'M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6M8 9h8v6H8Z',
 hide:'M2 12Q12-2 22 12Q12 26 2 12ZM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
 lock:'M5 11h14v10H5ZM8 11V7a4 4 0 0 1 8 0v4',unlock:'M5 11h14v10H5ZM8 11V7a4 4 0 0 1 8-1',
 only:'M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5M8 8h8v8H8Z',
 gear:'M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1M5.4 12a6.6 6.6 0 1 0 13.2 0 6.6 6.6 0 1 0-13.2 0M8.8 12a3.2 3.2 0 1 0 6.4 0 3.2 3.2 0 1 0-6.4 0',
 settings:'M3 6h4m4 0h10M3 12h11m4 0h3M3 18h5m4 0h9M7 4h4v4H7ZM14 10h4v4h-4ZM8 16h4v4H8Z',
 project:'M3 4h18v16H3ZM4 17l6-7 4 5 3-3 4 5M15 8h2',
 box2d:'M4 5h16v14H4ZM3 4h2v2H3ZM19 18h2v2h-2Z',polygon2d:'M3 10l7-7 11 5-3 12-13-2Z',
 polyline2d:'M3 18l6-12 6 10 6-9M2 17h2v2H2ZM20 6h2v2h-2Z',points2d:'M4 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0M10 17a2 2 0 1 0 4 0 2 2 0 1 0-4 0M16 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
 ellipse2d:'M2 12a10 7 0 1 0 20 0 10 7 0 1 0-20 0',cuboid2d:'M3 7l9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5M12 12v10',
 tag2d:'M3 3h9l10 10-9 9L3 12ZM7 7h2v2H7Z',brush:'M10 14L19 3q4-2 2 2l-8 12ZM10 14Q4 13 3 21q10 1 10-4',
 eraser:'M3 14L14 3l7 7-11 11H8ZM8 9l7 7M10 21h11',maskCut:'M3 10l7-7 11 5-3 12-13-2ZM8 12h8',
 finish:'M4 12l5 5L21 5',add:'M12 4v16M4 12h16',rotate:'M4 12a8 8 0 1 1 5 7M4 5v7h7',
 attach:'M4 5h12v12H4ZM17 13v9M12 18h10',hole:'M3 3h18v18H3ZM8 12h8M7 7h10v10H7Z',fillHoles:'M3 3h18v18H3ZM8 12h8M12 8v8',
 cut:'M3 3h12v6H9v6H3ZM9 9h12v12H9Z',join:'M2 5h12v4h8v11H9v-4H2Z',simplify:'M2 18L6 8l4 5 3-9 3 8 6 6M2 21h20',slice:'M4 4h10M20 9v11H9M4 15V4M3 21L21 3',
 delete:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7',
 prev:'M5 5v14M20 12H9m6-6l-6 6 6 6',next:'M19 5v14M4 12h11M9 6l6 6-6 6',many:'M3 8h12v13H3ZM7 4h12v13M11 1h11v12',
 front:'M8 3h13v13H8ZM5 8H3v13h13v-2M14 13V7m-3 3l3-3 3 3',back:'M3 3h13v13H3ZM19 8h2v13H8v-2M9 6v6m-3-3l3 3 3-3',group:'M2 6V2h4M18 2h4v4M22 18v4h-4M6 22H2v-4M6 6h7v7H6ZM11 11h7v7h-7Z',
 merge:'M4 4v4l8 7v6M20 4v4l-8 7M8 17l4 4 4-4',split:'M12 21v-8L4 4M12 13l8-9M4 10V4h6M14 4h6v6',
 occluded:'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18v18M15 6v12M18 9v6',outside:'M12 3H3v18h9M9 12h13l-5-5M22 12l-5 5',keyframe:'M12 3l9 9-9 9-9-9ZM12 9v6M9 12h6',
 undo:'M4 10h10q7 0 7 9M10 4l-6 6 6 6',redo:'M20 10H10q-7 0-7 9M14 4l6 6-6 6'
};
Object.assign(icons,{shapes:'M4 4h6v6H4ZM14 7a3 3 0 1 0 6 0 3 3 0 1 0-6 0M7 14l4 7H3ZM14 14h6v6h-6Z',edit:'M4 20l1-5L16 4l4 4L9 19ZM13 7l4 4',object:'M5 7h14v12H5ZM3 5h4v4H3ZM17 17h4v4h-4Z',copy:'M8 8h13v13H8ZM16 8V3H3v13h5',view:icons.settings,display:icons.settings,info:'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 11v6M12 7v.5',help:'M8 8q0-5 4-5t4 5q0 3-4 5v3M12 20v1',
 rotateLeft:icons.rotate,rotateRight:'M20 12a8 8 0 1 0-5 7M20 5v7h-7',cutFirst:'M9 21h12V9h-6v6H9ZM3 3h12v12H3Z',rect:icons.box2d,translate:icons.pan,create:icons.cuboid2d,polygon:icons.polygon2d});

const frames:Record<string,string>={};
/** The viewBox that centers an icon and draws it as large as the others, whatever its path leaves empty. */
export function frameOf(name:string){
 if(frames[name])return frames[name];
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),path=document.createElementNS('http://www.w3.org/2000/svg','path');
 svg.style.cssText='position:absolute;width:0;height:0;visibility:hidden';
 path.setAttribute('d',icons[name]);svg.append(path);document.body.append(svg);
 const {x,y,width,height}=path.getBBox();svg.remove();
 // The margin leaves room for the line itself.
 const size=Math.max(width,height)*1.12||24;
 return frames[name]=[x+width/2-size/2,y+height/2-size/2,size,size].map(e=>+e.toFixed(2)).join(' ');
}
