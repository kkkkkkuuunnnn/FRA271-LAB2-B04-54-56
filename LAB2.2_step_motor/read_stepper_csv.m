%% T = read_stepper_csv(csvFile)
%  อ่านไฟล์ผลของ StepperLabApp โดยบังคับให้คอลัมน์ข้อความเป็น string
%  (กันไม่ให้ MATLAB แปลง mode เช่น '1/2' เป็นวันที่)
function T = read_stepper_csv(csvFile)
opts = detectImportOptions(csvFile, 'Delimiter', ',');
txt  = intersect({'time','exp','mode','kind','tag'}, opts.VariableNames);
opts = setvartype(opts, txt, 'string');
num  = setdiff(opts.VariableNames, txt);
opts = setvartype(opts, num, 'double');
T = readtable(csvFile, opts);
end
