%% ======================================================================
%  add_speed_filter(fc, mdl)
%  เพิ่ม Low-Pass Filter อันดับหนึ่งให้สัญญาณ Motor Angular Velocity ใน Simulink
%
%    H(s) = wc / (s + wc)        ->  ดิสครีต (zero-order hold, Ts = 0.001 s ของโมเดล)
%    y[k] = a*y[k-1] + (1-a)*x[k],   a = exp(-2*pi*fc*Ts)
%    H(z) = (1-a) / (1 - a z^-1)
%
%  สิ่งที่สคริปต์ทำ (ในโมเดล MotorXploer.slx ของโฟลเดอร์นี้):
%    - บล็อก "Speed LPF" (Discrete Transfer Fcn) ต่อจาก Host Serial Rx1 ขา 2
%    - บล็อก "Display LPF" แสดงค่าที่กรองแล้ว
%    - เปิด Log ทั้ง "Motor Angular Velocity" (ดิบ) และ "Motor Angular Velocity (LPF)"
%    - บันทึก Bode plot ของ filter เป็น results\speed_lpf_bode.png
%    - เรียกซ้ำได้: ถ้ามี "Speed LPF" อยู่แล้ว จะแค่อัปเดตค่า fc
%
%  ใช้:  add_speed_filter        (fc = 10 Hz)
%        add_speed_filter(5)     (fc = 5 Hz)
%% ======================================================================
function add_speed_filter(fc, mdl)
if nargin < 1, fc = 10; end
if nargin < 2, mdl = 'MotorXploer'; end
cd(fileparts(mfilename('fullpath')));
load_system(mdl);
Ts = str2double(get_param(mdl,'FixedStep'));
if isnan(Ts), Ts = 0.001; end
a  = exp(-2*pi*fc*Ts);
num = sprintf('[%.10g]', 1-a);
den = sprintf('[1 %.10g]', -a);

rx  = [mdl '/Host Serial Rx1'];
flt = [mdl '/Speed LPF'];
dsp = [mdl '/Display LPF'];

if isempty(find_system(mdl,'SearchDepth',1,'Name','Speed LPF'))
    p  = get_param([mdl '/Display'],'Position');        % วางใต้ Display ของความเร็วดิบ
    x0 = p(1); y0 = p(4) + 400;
    add_block('simulink/Discrete/Discrete Transfer Fcn', flt, ...
              'Position',[x0-160 y0 x0-40 y0+40]);
    add_block('simulink/Sinks/Display', dsp, 'Position',[x0 y0 x0+110 y0+40]);
    add_line(mdl, 'Host Serial Rx1/2', 'Speed LPF/1', 'autorouting','on');
    h = add_line(mdl, 'Speed LPF/1', 'Display LPF/1', 'autorouting','on');
    set_param(h, 'Name', 'Motor Angular Velocity (LPF)');
end
set_param(flt, 'Numerator', num, 'Denominator', den, 'SampleTime', num2str(Ts));

% Log สัญญาณดิบ (Rx1 ขา 2) และสัญญาณที่กรองแล้ว
ph = get_param(rx,'PortHandles');  set_param(ph.Outport(2),'DataLogging','on');
ph = get_param(flt,'PortHandles'); set_param(ph.Outport(1),'DataLogging','on');
save_system(mdl);
fprintf('Speed LPF: fc = %g Hz, Ts = %g s, a = %.6f\n  num = %s, den = %s\n', fc, Ts, a, num, den);

% ---- Bode plot (คำนวณเองจาก H(z), ไม่ต้องใช้ toolbox)
if ~exist('results','dir'), mkdir('results'); end
f  = logspace(-1, log10(0.5/Ts), 400);
z  = exp(1j*2*pi*f*Ts);
H  = (1-a) ./ (1 - a./z);
fg = figure('Name','Speed LPF Bode');
tiledlayout(fg,2,1);
nexttile; semilogx(f, 20*log10(abs(H)), 'LineWidth',1.2); grid on; hold on;
xline(fc,'--',sprintf('f_c = %g Hz',fc)); yline(-3,':','-3 dB');
ylabel('Magnitude (dB)'); title(sprintf('Bode: 1st-order LPF, f_c = %g Hz, T_s = %g s', fc, Ts));
nexttile; semilogx(f, rad2deg(angle(H)), 'LineWidth',1.2); grid on; hold on;
xline(fc,'--'); yline(-45,':','-45°');
xlabel('Frequency (Hz)'); ylabel('Phase (deg)');
exportgraphics(fg, fullfile('results','speed_lpf_bode.png'));
fprintf('บันทึก Bode plot: results\\speed_lpf_bode.png\n');
end
