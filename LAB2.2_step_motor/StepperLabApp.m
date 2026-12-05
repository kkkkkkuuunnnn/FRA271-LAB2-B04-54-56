%% ======================================================================
%  StepperLabApp  -  FRA271 Lab 2.2 Stepper Motor : เก็บผลทุกการทดลองด้วย UI
%
%  เปิด:  StepperLabApp            (อยู่ในโฟลเดอร์เดียวกับ MotorXploer.slx)
%
%  การทดลอง (ตรง criteria):
%    Test   1/8 step 800 Hz (30 rpm) 5 s -> ต้องได้ ~3.14 rad/s ก่อนเริ่มจริง
%    S1     การทำงานจริงแต่ละโหมด: มุมต่อพัลส์ (6 rpm 10 s), หมุนช้า 2 fullstep/s, ความเรียบที่ 30 rpm
%    S2     ความถี่ขับ vs ความเร็วรอบ ทุกโหมด (15-240 rpm)
%    S3out  Pull-out: ramp ช้า 1 rev/s^2 จนเกิด Loss Step
%    S3in   Pull-in : สั่ง step ทันที เพิ่มทีละขั้น จนเกิด Loss Step
%    S4     Acceleration vs Loss Step (โหมดที่เลือก, หลายค่าความเร่ง)
%
%  ผลลัพธ์ (โฟลเดอร์ results\):
%    <EXP>_<เวลา>.csv        1 แถวต่อ 1 จุดทดลอง (เขียนทันทีหลังจบแต่ละจุด)
%    <EXP>_<เวลา>_raw.mat    สัญญาณดิบของทุกจุด (t, w, f_cmd) สำหรับพล็อต
%    กด "Summary" -> <EXP>_..._summary.csv (mean, SD ข้ามรอบทำซ้ำ)
%
%  ความปลอดภัย: STOP / ปิดหน้าต่าง / error -> EN = 1, Frequency = 0 ทันที
%    เปิดมอเตอร์ไม่เกิน "Max on/point" ต่อจุด, พัก "Cool-down" เมื่อเปิดสะสมครบ "Max on total"
%    Loss Step ระหว่าง ramp -> หยุดจุดนั้นทันที
%% ======================================================================
function StepperLabApp
cd(fileparts(mfilename('fullpath')));   % ทำงานในโฟลเดอร์ LAB2.2 step motor เสมอ
S = struct();                    % สถานะทั้งหมดของแอป (nested functions ใช้ร่วมกัน)
S.running = false; S.stopReq = false; S.simOn = false;
S.onAcc = 0; S.rows = {}; S.trace = {}; S.csv = ''; S.exp = '';
S.rto = []; S.inRows = {}; S.outRows = {};
MODES = struct('name',{'Full','1/2','1/4','1/8','1/16','1/32'}, ...
               'M',{[0 0 0],[0 0 1],[0 1 0],[0 1 1],[1 0 0],[1 0 1]}, ...   % [M2 M1 M0]
               'm',{1,2,4,8,16,32});

%% ------------------------------ UI ------------------------------------
fig = uifigure('Name','FRA271 Lab 2.2 Stepper Data Collector','Position',[60 60 1280 760]);
fig.CloseRequestFcn = @onClose;
g = uigridlayout(fig,[1 2]); g.ColumnWidth = {330,'1x'};

% ---- left: settings + buttons
L = uigridlayout(g,[24 2]); L.RowHeight = repmat({24},1,24); L.ColumnWidth = {150,'1x'};
L.Scrollable = 'on';
row = 0;
    function h = addField(label, val)
        row = row + 1;
        uilabel(L,'Text',label);
        if ischar(val), h = uieditfield(L,'text','Value',val);
        else,           h = uieditfield(L,'numeric','Value',val); end
    end
hMdl    = addField('Model', 'MotorXploer');
hCom    = addField('COM port', 'COM4');
hVref   = addField('VREF (mV)', 350);
hNs     = addField('Full steps/rev', 200);
hRep    = addField('Repeats', 3);
hMaxOn  = addField('Max on/point (s)', 15);
hMaxTot = addField('Max on total (s)', 30);
hCool   = addField('Cool-down (s)', 90);
hThr    = addField('Loss thr (deg)', 36);
hFmax   = addField('f max (Hz)', 30000);
hS4mode = addField('S4 mode (1..6)', 4);
hS4in   = addField('S4 start rpm', 60);
hS4top  = addField('S4 top rpm', 900);
hS4acc  = addField('S4 a (rev/s^2)', '2 4 8 16 32');
hResume = addField('Resume (1=ต่อไฟล์เดิม)', 1);

row = row + 1;
hSel = uidropdown(L,'Items',{'Test','S1','S2','S3out','S3in','S4','All (S1-S4)'},'Value','Test');
hSel.Layout.Row = row; hSel.Layout.Column = [1 2];
row = row + 1;
bRun = uibutton(L,'Text','RUN','BackgroundColor',[0.2 0.6 0.3],'FontColor','w', ...
                'FontWeight','bold','ButtonPushedFcn',@onRun);
bRun.Layout.Row = row; bRun.Layout.Column = 1;
bStop = uibutton(L,'Text','STOP (EN=1)','BackgroundColor',[0.8 0.2 0.2],'FontColor','w', ...
                 'FontWeight','bold','ButtonPushedFcn',@onStop);
bStop.Layout.Row = row; bStop.Layout.Column = 2;
row = row + 1;
bSum = uibutton(L,'Text','Summary (CSV)','ButtonPushedFcn',@onSummary);
bSum.Layout.Row = row; bSum.Layout.Column = 1;
bPlot = uibutton(L,'Text','Plot results','ButtonPushedFcn',@onPlot);
bPlot.Layout.Row = row; bPlot.Layout.Column = 2;
row = row + 1;
hStat = uilabel(L,'Text','พร้อม','FontWeight','bold','WordWrap','on');
hStat.Layout.Row = [row row+2]; hStat.Layout.Column = [1 2];

% ---- right: plot + table
R = uigridlayout(g,[2 1]); R.RowHeight = {'1x','1x'};
ax = uiaxes(R); grid(ax,'on');
xlabel(ax,'t (s)'); ylabel(ax,'\omega (rad/s)'); title(ax,'Live speed');
hW  = line(ax,nan,nan,'Color',[0 0.45 0.74],'LineWidth',1.2,'DisplayName','\omega measured');
hTh = line(ax,nan,nan,'Color',[0.85 0.33 0.1],'LineStyle','--','DisplayName','\omega theory');
legend(ax,'Location','northwest');
VARS = {'time','exp','rep','mode','m','kind','tag','f_Hz','rpm_cmd','a_steps_s2', ...
        'w_theory','w_mean','w_sd','err_pct','deg_per_pulse','loss','f_loss_Hz', ...
        'rpm_loss','on_s','vref_mV'};
tbl = uitable(R,'ColumnName',VARS,'Data',cell(0,numel(VARS)));

%% ------------------------- button callbacks ---------------------------
    function onRun(~,~)
        if S.running, return; end
        S.running = true; S.stopReq = false; bRun.Enable = 'off';
        try
            prepare();
            switch hSel.Value
                case 'Test',  runTest();
                case 'S1',    runS1();
                case 'S2',    runS2();
                case 'S3out', runS3out();
                case 'S3in',  runS3in();
                case 'S4',    runS4();
                case 'All (S1-S4)', runAll();
            end
            if S.stopReq, status('หยุดโดยผู้ใช้'); else, status(['เสร็จ ' S.exp]); end
        catch e
            status(['ERROR: ' e.message]);
            uialert(fig, e.message, 'Error');
        end
        motorOff(); stopSim(); saveRaw();
        S.running = false; bRun.Enable = 'on';
    end

    function onStop(~,~)
        S.stopReq = true;
        motorOff();
        status('STOP: EN = 1');
    end

    function onClose(~,~)
        S.stopReq = true; motorOff(); stopSim(); delete(fig);
    end

    function onSummary(~,~)
        [f,p] = uigetfile(fullfile('results','*.csv'),'เลือกไฟล์ผล');
        if isequal(f,0), return; end
        out = summarize(fullfile(p,f));
        status(['บันทึก ' out]);
    end

    function onPlot(~,~)
        [f,p] = uigetfile(fullfile('results','*.csv'),'เลือกไฟล์ผล');
        if isequal(f,0), return; end
        plot_stepper_results(fullfile(p,f));
    end

%% --------------------------- experiments ------------------------------
    function runTest()
        newExp('TEST');
        holdPoint(MODES(4), 800, 5, 1, 'test');            % 1/8 step, 30 rpm (เลี่ยง resonance ของ Full step)
        T = cell2table(S.rows(end,:),'VariableNames',VARS);
        ok = abs(T.w_mean - 3.1416) < 0.157;
        status(sprintf('Test: w_mean = %.3f rad/s (%s)', T.w_mean, tern(ok,'ผ่าน','ไม่ผ่าน: ตรวจ Coupling/Encoder/สาย')));
    end

    function runAll()
        % S1 -> S2 -> S3out -> S3in -> ตั้งช่วง rpm ของ S4 จากผล S3 -> S4 (แต่ละการทดลองได้ CSV แยก)
        steps = {@runS1, @runS2, @runS3out, @runS3in};
        for q = 1:numel(steps)
            steps{q}(); saveRaw();
            if S.stopReq, return; end
            if q == 3, S.outRows = S.rows; end
            if q == 4, S.inRows  = S.rows; end
        end
        setS4FromS3();
        runS4(); saveRaw();
    end

    function setS4FromS3()
        % start = pull-in ต่ำสุดข้ามรอบ - 30 rpm (>= 30), top = 1.3 x pull-out เฉลี่ย (ไม่เกิน f max)
        md = MODES(round(hS4mode.Value)); Ns = hNs.Value;
        Ti = cell2table(S.inRows,'VariableNames',VARS);  Ti = Ti(strcmp(Ti.mode,md.name),:);
        To = cell2table(S.outRows,'VariableNames',VARS); To = To(strcmp(To.mode,md.name),:);
        pin = [];
        for r = unique(Ti.rep)'
            Dr = Ti(Ti.rep==r,:); ok = Dr.rpm_cmd(Dr.loss==0 & cumsum(Dr.loss)==0);
            if isempty(ok), pin(end+1) = 30; else, pin(end+1) = max(ok); end %#ok<AGROW>
        end
        pout = mean(To.rpm_loss,'omitnan');
        rpmMax = hFmax.Value*60/(Ns*md.m);
        st = 60; if ~isempty(pin), st = max(30, min(pin) - 60); end
        tp = rpmMax; if ~isnan(pout), tp = min(rpmMax, 1.3*pout); end
        hS4in.Value = round(st); hS4top.Value = round(max(tp, st + 60));
        logLine(sprintf('S4 (%s): pull-in ต่ำสุด = %s rpm, pull-out เฉลี่ย = %.0f rpm -> start %d, top %d rpm', ...
                md.name, mat2str(pin), pout, hS4in.Value, hS4top.Value));
    end

    function runS1()
        newExp('S1');
        for r = 1:hRep.Value
            for k = 1:6
                md = MODES(k);
                holdPoint(md,  20*md.m, 10, r, 'angle');   % 6 rpm   -> มุมต่อพัลส์
                holdPoint(md,   2*md.m,  6, r, 'slow');    % 2 fullstep/s -> theta(t) ขั้นบันได
                holdPoint(md, 100*md.m,  5, r, '30rpm');   % 30 rpm  -> ความเรียบ (SD)
                if S.stopReq, return; end
            end
        end
    end

    function runS2()
        newExp('S2');
        rpmList = [15 30 60 120 180 240];
        for r = 1:hRep.Value
            for k = 1:6
                md = MODES(k);
                for rpm = rpmList
                    f = rpm*hNs.Value*md.m/60;
                    if f > hFmax.Value, continue; end
                    holdPoint(md, f, 5, r, sprintf('%drpm',rpm));
                    if S.stopReq, return; end
                end
            end
        end
    end

    function runS3out()
        newExp('S3out');
        for r = 1:hRep.Value
            for k = 1:6
                md = MODES(k); spr = hNs.Value*md.m;          % steps per rev
                f0 = 1*spr; fTop = min(hFmax.Value, 15*spr); % 60 -> 900 rpm
                rampPoint(md, f0, fTop, 1*spr, r, 'pullout'); % 1 rev/s^2
                if S.stopReq, return; end
            end
        end
    end

    function runS3in()
        newExp('S3in');
        for r = 1:hRep.Value
            for k = 1:6
                md = MODES(k);
                for rpm = 60:30:900                       % เพิ่มทีละ 30 rpm จนหลุด
                    f = rpm*hNs.Value*md.m/60;
                    if f > hFmax.Value, break; end
                    lost = holdPoint(md, f, 2, r, sprintf('%drpm',rpm), true);
                    if S.stopReq, return; end
                    if lost, break; end                   % จุดก่อนหน้า = Pull-in
                end
            end
        end
    end

    function runS4()
        newExp('S4');
        md = MODES(round(hS4mode.Value)); spr = hNs.Value*md.m;
        aRev = str2num(hS4acc.Value); %#ok<ST2NM>
        f0 = hS4in.Value/60*spr; fTop = min(hFmax.Value, hS4top.Value/60*spr);
        for r = 1:hRep.Value
            for a = aRev
                rampPoint(md, f0, fTop, a*spr, r, sprintf('a%grev', a));
                if S.stopReq, return; end
            end
            holdPoint(md, fTop, 2, r, 'aStep');            % a -> infinity
            if S.stopReq, return; end
        end
    end

%% -------------------------- measurement core --------------------------
    function lost = holdPoint(md, f, T, rep, tag, abortOnLoss)
        if nargin < 6, abortOnLoss = false; end   % จุดความถี่คงที่: บันทึก loss แต่เก็บต่อจนครบเวลา
        [skip, lost] = alreadyDone(md, rep, tag); if skip, return; end
        % ความถี่คงที่ f นาน T วินาที แล้ววัด
        assert(f <= hFmax.Value, 'f = %g Hz เกิน f max', f);
        T = min(T, hMaxOn.Value);
        k = 2*pi/(hNs.Value*md.m);                         % rad ต่อพัลส์
        setMode(md); setv('Stepper Frequency', 0); pause(0.3);
        status(sprintf('%s r%d %s  %.0f Hz (%.1f rpm)', S.exp, rep, md.name, f, f*60/(hNs.Value*md.m)));
        D = acquire(@(tt) f, T, k, abortOnLoss);
        if S.stopReq, lost = false; return; end      % กด STOP กลางจุด -> ไม่บันทึกจุดที่ไม่ครบ
        rec(md, rep, tag, 'const', f, NaN, k, D);
        lost = D.lost;
    end

    function rampPoint(md, f0, fTop, a, rep, tag)
        % เพิ่มความถี่เชิงเส้น a (steps/s^2) จาก f0 ถึง fTop, หยุดเมื่อ Loss Step
        if alreadyDone(md, rep, tag), return; end
        assert(fTop <= hFmax.Value, 'fTop เกิน f max');
        k = 2*pi/(hNs.Value*md.m);
        setMode(md); setv('Stepper Frequency', 0); pause(0.3);
        T = min(hMaxOn.Value, 0.6 + (fTop - f0)/a + 0.5);   % ค้าง f0 0.6 s ก่อนเร่ง
        status(sprintf('%s r%d %s  ramp %.0f->%.0f Hz, a=%.0f steps/s^2', S.exp, rep, md.name, f0, fTop, a));
        D = acquire(@(tt) min(fTop, f0 + a*max(0, tt - 0.6)), T, k, true);
        if S.stopReq, return; end
        rec(md, rep, tag, 'ramp', f0, a, k, D);
    end

    function D = acquire(fFun, T, k, abortOnLoss)
        % เปิดมอเตอร์ แล้วอ่าน Meas Display = [t_sim, P, theta, w_LPF] ซึ่ง integrate ทุก 1 ms ใน Simulink
        % Loss Step: มุมที่สั่ง (k*P) - มุมที่วัดได้ (|theta|) โตขึ้นเกิน thr หลังช่วงเริ่ม 0.5 s
        thr = deg2rad(hThr.Value);
        n = ceil(T/0.002) + 500; t = nan(n,1); w = t; fc = t; th = t; pc = t; i = 0;
        lost = false; lastF = -1; dRef = NaN; fLoss = NaN; nLow = 0;
        v0 = readM(); t0 = tic;
        setv('Stepper Frequency', fFun(0)); lastF = fFun(0);
        setv('EN', 0);
        while true
            v = readM(); tt = v(1) - v0(1);
            if tt >= T || toc(t0) > T + 5 || S.stopReq, break; end
            f = fFun(max(tt,0));
            if abs(f - lastF) > 0.5, setv('Stepper Frequency', f); lastF = f; end
            i = i + 1; t(i) = tt; fc(i) = f;
            pc(i) = v(2) - v0(2); th(i) = abs(v(3) - v0(3)); w(i) = abs(v(4));
            if abortOnLoss
                % ramp / pull-in: Loss Step = มอเตอร์หยุด (stall) -> omega < 25% ของที่สั่ง ติดกัน 2 ตัวอย่าง
                % (ไม่ใช้มุมสะสม เพราะ latency ของ serial+encoder ทำให้มุมที่วัดตามหลังมากขึ้นเมื่อเร่ง)
                if tt >= 0.5 && k*f > 3 && w(i) < 0.25*k*f, nLow = nLow + 1; else, nLow = 0; end
                if nLow >= 2
                    lost = true;
                    jj = find(w(1:i) >= 0.7*k*fc(1:i), 1, 'last');   % จุดสุดท้ายที่ยังหมุนตาม
                    if isempty(jj), fLoss = f; else, fLoss = fc(jj); end
                    break;
                end
            elseif tt >= 0.5                              % ความถี่คงที่: ดูมุมที่หายไป (slip บางส่วน)
                d = k*pc(i) - th(i);
                if isnan(dRef), dRef = d; end
                if ~lost && d - dRef > thr, lost = true; fLoss = f; end
            end
            if mod(i,10) == 0
                set(hW,'XData',t(1:i),'YData',w(1:i));
                set(hTh,'XData',t(1:i),'YData',k*fc(1:i));
                drawnow limitrate;
            end
            pause(0.002);
        end
        motorOff();
        S.onAcc = S.onAcc + toc(t0);
        D = struct('t',t(1:i),'w',w(1:i),'fc',fc(1:i),'th',th(1:i),'pc',pc(1:i),'lost',lost,'fLoss',fLoss);
        set(hW,'XData',D.t,'YData',D.w); set(hTh,'XData',D.t,'YData',k*D.fc); drawnow;
        pause(2);                                          % พักสั้นระหว่างจุด
        if S.onAcc >= hMaxTot.Value, coolDown(); end
    end

    function rec(md, rep, tag, kind, f, a, k, D)
        % คำนวณผลของจุด แล้วเขียนลง CSV ทันที
        Ns = hNs.Value; t = D.t; on = 0; if ~isempty(t), on = t(end); end
        wTh = NaN; wM = NaN; wS = NaN; err = NaN; dpp = NaN; fL = NaN;
        if strcmp(kind,'const') && numel(t) > 10
            j = find(t >= 0.4*t(end), 1);                  % ช่วงคงตัว
            wTh = k*f;
            wM  = (D.th(end) - D.th(j)) / (t(end) - t(j));  % ความเร็วเฉลี่ยจากมุมที่ integrate แล้ว
            wS  = std(D.w(j:end));                          % ความกระเพื่อมของ omega (หลัง LPF 10 Hz)
            err = (wM - wTh)/wTh*100;
            dP = D.pc(end) - D.pc(j);
            if dP > 0, dpp = rad2deg((D.th(end) - D.th(j))/dP); end      % มุมจริงต่อพัลส์ (ช่วงคงตัว)
        end
        if D.lost, fL = D.fLoss; end
        rowv = {datestr(now,'yyyy-mm-dd HH:MM:SS'), S.exp, rep, md.name, md.m, kind, tag, ...
                f, f*60/(Ns*md.m), a, wTh, wM, wS, err, dpp, double(D.lost), fL, ...
                fL*60/(Ns*md.m), on, hVref.Value};
        S.rows(end+1,:) = rowv;
        S.trace{end+1} = struct('exp',S.exp,'rep',rep,'mode',md.name,'m',md.m,'kind',kind, ...
                                'tag',tag,'t',D.t,'w',D.w,'th',D.th,'pulses',D.pc, ...
                                'f_cmd',D.fc,'k',k,'lost',D.lost);
        appendCsv(rowv);
        tbl.Data = S.rows(max(1,end-200):end,:);
        scroll(tbl,'bottom');
    end

%% ------------------------------ helpers -------------------------------
    function prepare()
        mdl = hMdl.Value; load_system(mdl);
        if isempty(find_system(mdl,'SearchDepth',1,'Name','Meas Display')), add_meas_blocks(mdl); end
        if ~exist('results','dir'), mkdir('results'); end
        blks = {'Host Serial Setup','Host Serial Rx1','Host Serial Tx'};
        for b = 1:3                                      % ตั้ง COM ตรง ๆ (auto port ใช้ไม่ได้)
            try, set_param([mdl '/' blks{b}],'port',hCom.Value); catch, end
        end
        setv('PWM Range',0); motorOff(); setv('DIR',0);
        S.onAcc = 0;
        startSim();
    end

    function newExp(name)
        % Resume = 1: ถ้ามีไฟล์ <name>_*.csv อยู่แล้ว ต่อไฟล์ล่าสุด และข้ามจุดที่เก็บแล้ว
        S.exp = name; S.rows = cell(0,numel(VARS)); S.trace = {}; S.done = containers.Map();
        old = dir(fullfile('results', [name '_*.csv']));
        old = old(~contains({old.name}, '_summary'));
        if hResume.Value == 1 && ~isempty(old)
            [~, ix] = max([old.datenum]);
            S.csv = fullfile('results', old(ix).name);
            T = read_stepper_csv(S.csv);
            for q = 1:height(T)
                rw = table2cell(T(q,:));
                for c = 1:numel(rw), if isstring(rw{c}), rw{c} = char(rw{c}); end, end
                S.rows(end+1,:) = rw;
                S.done(pointKey(rw{3}, rw{4}, rw{7})) = q;
            end
            rf = strrep(S.csv,'.csv','_raw.mat');
            if exist(rf,'file'), Rr = load(rf); S.trace = Rr.tr; end
            logLine(sprintf('Resume %s: มีแล้ว %d จุด (%s)', name, height(T), S.csv));
        else
            S.csv = fullfile('results', sprintf('%s_%s.csv', name, datestr(now,'yyyymmdd_HHMMSS')));
            fid = fopen(S.csv,'w'); fprintf(fid,'%s\n', strjoin(VARS,',')); fclose(fid);
        end
        tbl.Data = S.rows(max(1,end-200):end,:);
    end

    function k = pointKey(rep, mode, tag)
        k = sprintf('%d|%s|%s', round(rep), char(mode), char(tag));
    end

    function [skip, lost] = alreadyDone(md, rep, tag)
        skip = false; lost = false;
        if isfield(S,'done') && isKey(S.done, pointKey(rep, md.name, tag))
            skip = true; lost = S.rows{S.done(pointKey(rep, md.name, tag)), 16} == 1;
        end
    end

    function appendCsv(v)
        fid = fopen(S.csv,'a');
        for j = 1:numel(v)
            x = v{j};
            if ischar(x), fprintf(fid,'%s',x); elseif isnan(x), fprintf(fid,''); else, fprintf(fid,'%.6g',x); end
            if j < numel(v), fprintf(fid,','); end
        end
        fprintf(fid,'\n'); fclose(fid);
    end

    function saveRaw()
        if isempty(S.trace) || isempty(S.csv), return; end
        tr = S.trace; meta = struct('Ns',hNs.Value,'vref_mV',hVref.Value,'thr_deg',hThr.Value); %#ok<NASGU>
        save(strrep(S.csv,'.csv','_raw.mat'),'tr','meta');
    end

    function coolDown()
        motorOff();
        logLine(sprintf('พักให้มอเตอร์เย็น %d s', round(hCool.Value)));
        for s = round(hCool.Value):-1:1
            if S.stopReq, break; end
            hStat.Text = sprintf('พักให้มอเตอร์เย็น %d s', s); drawnow limitrate; pause(1);
        end
        S.onAcc = 0;
    end

    function startSim()
        mdl = hMdl.Value;
        if ~strcmp(get_param(mdl,'SimulationStatus'),'stopped')
            set_param(mdl,'SimulationCommand','stop'); pause(1);
        end
        set_param(mdl,'StopTime','inf','SimulationCommand','start');
        t0 = tic;
        while ~strcmp(get_param(mdl,'SimulationStatus'),'running')
            pause(0.2); assert(toc(t0) < 20, 'Simulation ไม่เริ่ม (ตรวจ COM port / กด Reset บอร์ด)');
        end
        S.simOn = true; pause(1.5);
        S.rto = get_param([mdl '/Meas Display'],'RuntimeObject'); % [t, P, theta, w_LPF]
    end

    function stopSim()
        try
            mdl = hMdl.Value;
            if ~strcmp(get_param(mdl,'SimulationStatus'),'stopped')
                set_param(mdl,'SimulationCommand','stop');
            end
        catch
        end
        S.simOn = false;
    end

    function v = readM()
        try
            v = double(S.rto.InputPort(1).Data(:)');
        catch
            logLine('RuntimeObject หาย (sim หยุด?) -> เริ่ม Simulation ใหม่');
            setv('EN',1); startSim();
            v = double(S.rto.InputPort(1).Data(:)');
        end
    end

    function motorOff()
        try, setv('EN',1); setv('Stepper Frequency',0); catch, end
    end

    function setMode(md)
        setv('M2', md.M(1)); setv('M1', md.M(2)); setv('M0', md.M(3));
    end

    function setv(name, val)
        set_param([hMdl.Value '/' name], 'Value', num2str(val, 10));
    end

    function status(s)
        hStat.Text = s; drawnow limitrate; logLine(s);
    end

    function logLine(s)
        try
            fid = fopen(fullfile('results','run_log.txt'),'a');
            fprintf(fid,'%s  %s\n', datestr(now,'yyyy-mm-dd HH:MM:SS'), s); fclose(fid);
        catch
        end
    end
end

%% ------------------------- standalone helpers -------------------------
function out = summarize(csvFile)
% mean และ SD ข้ามรอบทำซ้ำ ต่อ (tag, mode, f)
T = read_stepper_csv(csvFile);
G = groupsummary(T, {'exp','tag','mode','m','kind','f_Hz','rpm_cmd','a_steps_s2'}, {'mean','std'}, ...
    {'w_theory','w_mean','w_sd','err_pct','deg_per_pulse','loss','f_loss_Hz','rpm_loss'});
out = strrep(csvFile,'.csv','_summary.csv');
writetable(G, out);
end

function y = tern(c, a, b)
if c, y = a; else, y = b; end
end
