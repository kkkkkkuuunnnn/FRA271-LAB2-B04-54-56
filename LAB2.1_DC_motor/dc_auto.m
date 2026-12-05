%% dc_auto: การทดลองที่ทำได้อัตโนมัติ (ไม่ต้องต่อสายเพิ่ม) ทำซ้ำ 3 รอบ
%  E1  Offset ของ WCS1700 ที่ PWM = 0 นาน 10 s
%  E5  Duty 50% นาน 12 s ที่ f_PWM = 1, 5, 10, 15, 20 kHz  (FFT / LPF)
%  E4  Sign-Magnitude: กวาด -100% ถึง +100% ทีละ 10% (2.5 s/จุด) และกลับทิศ +50% <-> -50%
warning('off','all');
F = [1000 5000 10000 15000 20000];
for r = 1:3
    dc_run(sprintf('E1_offset_r%d',r), [10 0], 20000);
    for f = F
        dc_run(sprintf('E5_r%d_f%d',r,f), [12 50], f);
    end
    d = (-100:10:100)';
    dc_run(sprintf('E4_SM_sweep_r%d',r), [2.5*ones(size(d)) d], 20000);
    dc_run(sprintf('E4_SM_reverse_r%d',r), [3 50; 3 -50; 3 50; 3 -50], 20000);
    pause(10);                                   % พักมอเตอร์ระหว่างรอบ
end
disp('dc_auto เสร็จ');
