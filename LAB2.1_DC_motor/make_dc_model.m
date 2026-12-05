%% make_dc_model(com)
%  สร้าง MotorXploer_DC.slx จาก MotorXploer.slx (โฟลเดอร์ LAB2.2) สำหรับ Lab 2.1
%   - PWM Range: Constant -> From Workspace (pwm_prof = [t, PWM Range]) สั่ง Duty ตามเวลา
%   - Motor Frequency = ตัวแปร mf (Hz), Stepper ปิด (EN = 1)
%   - DC Log (To Workspace 'dclog', 1 kHz) = [t, omega, LoadCell raw, Current raw, PWM echo, omega LPF]
%  ใช้ Waijung Host Serial เหมือนเดิม ตั้งพอร์ตตรง (auto port ใช้ไม่ได้)
function make_dc_model(com)
if nargin < 1, com = 'COM4'; end
here = fileparts(mfilename('fullpath')); cd(here);
mdl = 'MotorXploer_DC';
bdclose('all');
copyfile(fullfile(here,'..','LAB2.2 step motor','MotorXploer.slx'), fullfile(here,[mdl '.slx']), 'f');
load_system('simulink'); load_system(mdl);
for b = {'Host Serial Setup','Host Serial Rx1','Host Serial Tx'}
    try, set_param([mdl '/' b{1}],'port',com); catch e, warning('%s: %s', b{1}, e.message); end
end
replace_block(mdl,'Name','PWM Range','simulink/Sources/From Workspace','noprompt');
p = [mdl '/PWM Range'];
set_param(p,'VariableName','pwm_prof','SampleTime','0.001','Interpolate','off', ...
          'OutputAfterFinalValue','Holding final value');
set_param([mdl '/Motor Frequency'],'Value','mf');
set_param([mdl '/EN'],'Value','1');
set_param([mdl '/Stepper Frequency'],'Value','0');

pos = get_param([mdl '/Display'],'Position'); x = pos(1) + 450; y = pos(2);
add_block('simulink/Sources/Clock',[mdl '/DC Clock'],'Position',[x y x+30 y+30]);
add_block('simulink/Signal Routing/Mux',[mdl '/DC Mux'],'Inputs','6','Position',[x+200 y x+205 y+260]);
add_block('simulink/Sinks/To Workspace',[mdl '/DC Log'],'VariableName','dclog','SaveFormat','Array', ...
          'MaxDataPoints','inf','SampleTime','0.001','Position',[x+250 y+110 x+340 y+140]);
add_line(mdl,'DC Clock/1','DC Mux/1','autorouting','on');
src = {'Host Serial Rx1/2','Host Serial Rx1/3','Host Serial Rx1/4','Host Serial Rx1/5','Speed LPF/1'};
for k = 1:5
    c = sprintf('DC c%d',k);
    add_block('simulink/Signal Attributes/Data Type Conversion',[mdl '/' c],'OutDataTypeStr','double', ...
              'Position',[x+80 y+40*k x+140 y+40*k+25]);
    add_line(mdl, src{k}, [c '/1'], 'autorouting','on');
    add_line(mdl, [c '/1'], sprintf('DC Mux/%d',k+1), 'autorouting','on');
end
add_line(mdl,'DC Mux/1','DC Log/1','autorouting','on');
set_param(mdl,'ReturnWorkspaceOutputs','on');
save_system(mdl);
fprintf('สร้าง %s.slx แล้ว (port %s)\n', mdl, com);
end
