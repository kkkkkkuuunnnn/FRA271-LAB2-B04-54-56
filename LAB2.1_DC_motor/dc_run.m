%% R = dc_run(tag, segs, mf)
%  รันหนึ่งชุดการทดลองผ่าน Waijung แล้วบันทึกข้อมูล 1 kHz ลง results\<tag>_<เวลา>.mat
%   segs : N x 2 = [ระยะเวลา (s), Duty (%) แบบมีเครื่องหมาย]  เช่น [12 50]
%   mf   : ความถี่ PWM (Hz, 0-20000)
%  เพิ่ม 0% ก่อน 0.5 s และหลัง 1.5 s เสมอ เพื่อให้จบที่มอเตอร์หยุด
function R = dc_run(tag, segs, mf, idle)
if nargin < 4, idle = 0; end        % Duty ขณะพัก: 0 (Sign-Magnitude) หรือ 50 (Locked Anti-Phase = หยุด)
here = fileparts(mfilename('fullpath')); cd(here);
mdl = 'MotorXploer_DC'; load_system(mdl);
segs = [0.5 idle; segs; 1.5 idle];
t = [0; cumsum(segs(:,1))];
prof = [t(1:end-1), segs(:,2)/100*65535; t(end), idle/100*65535];
assignin('base','pwm_prof',prof); assignin('base','mf',mf);
T = t(end);
fprintf('%s: f = %g Hz, T = %.1f s ... ', tag, mf, T);
t0 = tic;
try
    out = sim(mdl,'StopTime',num2str(T),'ReturnWorkspaceOutputs','on');
catch e
    assignin('base','pwm_prof',[0 idle/100*65535]);
    try, sim(mdl,'StopTime','1'); catch, end          % สั่ง 0 ซ้ำเพื่อหยุดมอเตอร์
    rethrow(e);
end
wall = toc(t0);
d = out.get('dclog');
R = struct('tag',tag,'mf',mf,'prof',prof,'t',d(:,1),'w',d(:,2),'load',d(:,3), ...
           'iraw',d(:,4),'pwm_echo',d(:,5),'wlpf',d(:,6),'wall',wall,'time',datestr(now));
if ~exist('results','dir'), mkdir('results'); end
save(fullfile('results',sprintf('%s_%s.mat',tag,datestr(now,'yyyymmdd_HHMMSS'))),'-struct','R');
fprintf('%d samples, wall %.1f s\n', numel(R.t), wall);
end
