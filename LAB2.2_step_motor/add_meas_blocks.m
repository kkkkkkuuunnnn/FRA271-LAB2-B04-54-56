%% ======================================================================
%  add_meas_blocks(mdl)
%  เพิ่มบล็อกวัดแบบ integrate ใน Simulink (ทำงานทุก Ts = 1 ms บนโมเดล)
%    Meas Display = [ t_sim , P , theta , w_LPF ]
%      t_sim : เวลาในการจำลอง (s)                       (Clock)
%      P     : จำนวนพัลส์ที่สั่ง = sum(f_step * Ts)       (Discrete-Time Integrator)
%      theta : มุมที่วัดได้ = sum(omega * Ts)  (rad)       (Discrete-Time Integrator)
%      w_LPF : ความเร็วหลัง Speed LPF (rad/s)
%  แอปอ่านค่าเหล่านี้แทนการ integrate เองใน MATLAB ซึ่ง poll ได้ช้าและพลาดช่วงกระตุกของ step
%% ======================================================================
function add_meas_blocks(mdl)
if nargin < 1, mdl = 'MotorXploer'; end
cd(fileparts(mfilename('fullpath')));
load_system(mdl);
Ts = str2double(get_param(mdl,'FixedStep')); if isnan(Ts), Ts = 0.001; end
if isempty(find_system(mdl,'SearchDepth',1,'Name','Speed LPF'))
    add_speed_filter(10, mdl);
end
names = {'Meas Clock','Meas f2d','Meas w2d','Meas P','Meas Theta','Meas Mux','Meas Display','Meas l2d'};
for i = 1:numel(names)                       % เรียกซ้ำได้: ลบของเดิมก่อน
    b = [mdl '/' names{i}];
    if ~isempty(find_system(mdl,'SearchDepth',1,'Name',names{i}))
        delete_line(find_system(mdl,'FindAll','on','Type','line','DstBlockHandle',get_param(b,'Handle')));
        delete_line(find_system(mdl,'FindAll','on','Type','line','SrcBlockHandle',get_param(b,'Handle')));
        delete_block(b);
    end
end
p = get_param([mdl '/Speed LPF'],'Position'); x = p(1); y = p(4) + 120;
I = 'simulink/Discrete/Discrete-Time Integrator';
add_block('simulink/Sources/Clock',[mdl '/Meas Clock'],'Position',[x y x+30 y+30]);
add_block('simulink/Signal Attributes/Data Type Conversion',[mdl '/Meas f2d'], ...
          'OutDataTypeStr','double','Position',[x y+60 x+60 y+90]);
add_block('simulink/Signal Attributes/Data Type Conversion',[mdl '/Meas w2d'], ...
          'OutDataTypeStr','double','Position',[x y+120 x+60 y+150]);
add_block('simulink/Signal Attributes/Data Type Conversion',[mdl '/Meas l2d'], ...
          'OutDataTypeStr','double','Position',[x+100 y+170 x+160 y+200]);
add_block(I,[mdl '/Meas P'],'SampleTime',num2str(Ts),'Position',[x+100 y+60 x+140 y+90]);
add_block(I,[mdl '/Meas Theta'],'SampleTime',num2str(Ts),'Position',[x+100 y+120 x+140 y+150]);
add_block('simulink/Signal Routing/Mux',[mdl '/Meas Mux'],'Inputs','4', ...
          'Position',[x+200 y x+205 y+190]);
add_block('simulink/Sinks/Display',[mdl '/Meas Display'],'Position',[x+240 y+70 x+420 y+120]);
for b = {'Meas P','Meas Theta'}
    set_param([mdl '/' b{1}],'IntegratorMethod','Integration: Forward Euler','gainval','1');
end
add_line(mdl,'Stepper Frequency/1','Meas f2d/1','autorouting','on');
add_line(mdl,'Host Serial Rx1/2','Meas w2d/1','autorouting','on');
add_line(mdl,'Meas f2d/1','Meas P/1','autorouting','on');
add_line(mdl,'Meas w2d/1','Meas Theta/1','autorouting','on');
add_line(mdl,'Meas Clock/1','Meas Mux/1','autorouting','on');
add_line(mdl,'Meas P/1','Meas Mux/2','autorouting','on');
add_line(mdl,'Meas Theta/1','Meas Mux/3','autorouting','on');
add_line(mdl,'Speed LPF/1','Meas l2d/1','autorouting','on');
add_line(mdl,'Meas l2d/1','Meas Mux/4','autorouting','on');
add_line(mdl,'Meas Mux/1','Meas Display/1','autorouting','on');
save_system(mdl);
fprintf('เพิ่ม Meas Display = [t, P, theta, w_LPF] แล้ว (Ts = %g s)\n', Ts);
end
