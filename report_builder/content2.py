# -*- coding: utf-8 -*-
from content_dc import DC, APPX_DC
from content_st import ST, APPX_ST
from content_bl import BL, APPX_BL
NAMES = ["นายอิทธิพัทธ์ ภูดวงจิต 68340500056", "นายอภิรักษ์ ลาเจริญ 68340500054"]
OBJECTIVES = [
    "เพื่อหาค่าคงที่และสร้าง Motor Characteristic Curve ของ DC Motor และศึกษาผลของ PWM, Duty Cycle และโหมดการขับ H-Bridge ต่อความเร็ว กระแส และประสิทธิภาพ",
    "เพื่อออกแบบ Signal Conditioning ของสัญญาณกระแส และ Low-Pass Filter ของสัญญาณความเร็วจากการวิเคราะห์ FFT",
    "เพื่อศึกษาการขับ Stepper Motor ในแต่ละโหมด ความสัมพันธ์ระหว่างความถี่กับความเร็ว และเงื่อนไขของ Loss Step",
    "เพื่อศึกษาสัญญาณ Back EMF 3 เฟสของ BLDC Motor ที่ขับแบบ 6-Step Sensorless และคำนวณความเร็วจากความถี่ของสัญญาณ",
    "เพื่อฝึกออกแบบการทดลองตามหลักวิทยาศาสตร์ ทำซ้ำ และเปรียบเทียบผลกับทฤษฎีและ Datasheet",
]

def merge_refs(lab):
    out, links, i = [], [], 0
    while i < len(lab):
        b = lab[i]
        if b[0] == 'sec' and b[1].startswith('อ้างอิง'):
            i += 1
            while i < len(lab) and lab[i][0] == 'link':
                if lab[i][1] not in links: links.append(lab[i][1])
                i += 1
            continue
        out.append(b); i += 1
    return out + [('exp', "อ้างอิง")] + [('link', u) for u in links]

ALL = merge_refs(DC) + merge_refs(ST) + merge_refs(BL) + [('appendix', "ภาคผนวก")] + APPX_DC + APPX_ST + APPX_BL
