%% dc_cal: Calibration WCS1700 กับ Multimeter (ต่ออนุกรมกับมอเตอร์)
%  ค้างแต่ละระดับ 15 s ตามลำดับ ให้อ่านค่ากระแสจาก Multimeter ช่วงวินาทีที่ 8-14 ของแต่ละขั้น
lv = [0 30 60 100 -30 -60 -100];
fprintf('ลำดับ Duty (ขั้นละ 15 s): %s\n', mat2str(lv));
dc_run('E1_cal', [15*ones(numel(lv),1) lv(:)], 20000);
