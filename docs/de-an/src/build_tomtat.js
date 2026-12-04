const fs=require('fs');const D=require('docx');
const {Document,Packer,Paragraph,TextRun,AlignmentType}=D;
const FONT='Times New Roman';const cm=x=>Math.round(x*567);
const L=fs.readFileSync(__dirname+'/tomtat.md','utf8').split('\n').filter(x=>x.trim());
function runs(t){const out=[];const re=/\*\*([^*]+)\*\*/g;let last=0,m;while((m=re.exec(t))){if(m.index>last)out.push(new TextRun({text:t.slice(last,m.index),font:FONT}));out.push(new TextRun({text:m[1],font:FONT,bold:true}));last=m.index+m[0].length}if(last<t.length)out.push(new TextRun({text:t.slice(last),font:FONT}));return out}
const kids=L.map((l,i)=>i===0?new Paragraph({alignment:AlignmentType.CENTER,spacing:{after:120},children:[new TextRun({text:l,font:FONT,bold:true})]}):i<4?new Paragraph({alignment:AlignmentType.CENTER,spacing:{before:0},children:runs(l)}):new Paragraph({alignment:AlignmentType.JUSTIFIED,indent:{firstLine:cm(1)},children:runs(l)}));
const doc=new Document({styles:{default:{document:{run:{font:FONT,size:28},paragraph:{spacing:{before:120,after:0,line:360,lineRule:D.LineRuleType.AUTO}}}}},sections:[{properties:{page:{size:{width:11906,height:16838},margin:{top:cm(3.5),bottom:cm(3),left:cm(3.5),right:cm(2)}}},children:kids}]});
Packer.toBuffer(doc).then(b=>fs.writeFileSync(__dirname+'/out/Tom_tat_de_an_ViHippoRAG.docx',b));
