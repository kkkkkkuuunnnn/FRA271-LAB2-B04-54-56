%% ======================================================================
%  plot_stepper_results(csvFile)
%  สร้างกราฟสำหรับรายงานจากไฟล์ผลของ StepperLabApp แล้วบันทึก .png ใน results\
%    S1    : theta(t) หมุนช้า (Full, 1/4, 1/32) + มุมต่อพัลส์ + SD ความเร็วที่ 30 rpm
%    S2    : omega vs f (log) ทุกโหมด + omega วัด vs ทฤษฎี (y = x)
%    S3out : rpm ที่เกิด Loss Step (Pull-out) ต่อโหมด + ตัวอย่าง omega(t)
%    S3in  : Pull-in rpm ต่อโหมด
%    S4    : rpm ที่เกิด Loss Step vs ความเร่ง alpha
%% ======================================================================
function plot_stepper_results(csvFile)
T = read_stepper_csv(csvFile);
rawF = strrep(csvFile,'.csv','_raw.mat');
tr = {}; if exist(rawF,'file'), R = load(rawF); tr = R.tr; end
exp = T.exp(1);
base = erase(csvFile,'.csv');
modes = ["Full","1/2","1/4","1/8","1/16","1/32"];
mval  = [1 2 4 8 16 32];

switch exp
  case "S1"
    f1 = figure('Name','S1 slow rotation');
    hold on; grid on;
    for nm = ["Full","1/4","1/32"]
        x = pick(tr, @(s) s.mode==nm && strcmp(s.tag,'slow') && s.rep==1);
        if ~isempty(x), plot(x.t, rad2deg(x.th), 'DisplayName', nm); end
    end
    xlabel('t (s)'); ylabel('\theta (deg)'); legend('Location','northwest');
    title('มุมเพลาขณะหมุน 2 full steps/s');
    exportgraphics(f1, base + "_theta_slow.png");

    f2 = figure('Name','S1 per mode'); tiledlayout(1,2);
    nexttile; A = T(T.tag=="angle",:);
    [mu,sd] = bymode(A, 'deg_per_pulse', modes);
    errorbar(1:6, mu, sd, 'o-'); hold on; plot(1:6, 1.8./mval, 'x--');
    set(gca,'XTick',1:6,'XTickLabel',modes,'YScale','log'); grid on;
    ylabel('deg / pulse'); legend('วัดได้','ทฤษฎี 1.8/m'); title('มุมต่อพัลส์');
    nexttile; B = T(T.tag=="30rpm",:);
    [mu,sd] = bymode(B, 'w_sd', modes);
    bar(mu); hold on; errorbar(1:6, mu, sd, 'k.');
    set(gca,'XTickLabel',modes); grid on; ylabel('SD of \omega (rad/s)'); title('ความเรียบที่ 30 rpm');
    exportgraphics(f2, base + "_modes.png");

  case "S2"
    f1 = figure('Name','S2'); tiledlayout(1,2);
    nexttile; hold on; grid on;
    for i = 1:6
        D = T(T.mode==modes(i),:);
        [fu,~,g] = unique(D.f_Hz);
        plot(fu, accumarray(g, D.w_mean, [], @mean), 'o-', 'DisplayName', modes(i));
    end
    set(gca,'XScale','log'); xlabel('f_{STEP} (Hz)'); ylabel('\omega (rad/s)');
    legend('Location','northwest'); title('ความถี่ขับ vs ความเร็ว');
    nexttile; hold on; grid on;
    scatter(T.w_theory, T.w_mean, 25, 'filled');
    lim = [0 max([T.w_theory; T.w_mean])*1.05]; plot(lim, lim, 'k--');
    xlabel('\omega theory = 2\pi f/(N_s m)'); ylabel('\omega measured'); title('วัด vs ทฤษฎี');
    exportgraphics(f1, base + ".png");

  case {"S3out","S3in"}
    f1 = figure('Name',exp);
    if exp == "S3out"
        [mu,sd] = bymode(T, 'rpm_loss', modes); ttl = 'Pull-out (ramp 1 rev/s^2)';
    else
        mu = nan(1,6); sd = mu;
        for i = 1:6                                  % pull-in = rpm สูงสุดที่ยังไม่ loss ต่อรอบ
            D = T(T.mode==modes(i),:); pr = [];
            for r = unique(D.rep)'
                Dr = sortrows(D(D.rep==r,:),'rpm_cmd');
                ok = Dr.rpm_cmd(Dr.loss==0 & cumsum(Dr.loss)==0);
                if ~isempty(ok), pr(end+1) = max(ok); end %#ok<AGROW>
            end
            if ~isempty(pr), mu(i) = mean(pr); sd(i) = std(pr); end
        end
        ttl = 'Pull-in (start ทันที)';
    end
    bar(mu); hold on; errorbar(1:6, mu, sd, 'k.');
    set(gca,'XTickLabel',modes); grid on; ylabel('rpm'); title(ttl);
    exportgraphics(f1, base + ".png");
    x = pick(tr, @(s) s.lost);
    if ~isempty(x)
        f2 = figure('Name','Loss example');
        plot(x.t, x.w, x.t, x.k*x.f_cmd, '--'); grid on;
        xlabel('t (s)'); ylabel('\omega (rad/s)'); legend('วัดได้','ทฤษฎีจากความถี่สั่ง');
        title(sprintf('ตัวอย่าง Loss Step: %s %s', x.mode, x.tag));
        exportgraphics(f2, base + "_loss_example.png");
    end

  case "S4"
    D = T(T.kind=="ramp",:);
    D.alpha = 2*pi*D.a_steps_s2 ./ (200*D.m);
    [au,~,g] = unique(D.alpha);
    mu = accumarray(g, D.rpm_loss, [], @(v) mean(v,'omitnan'));
    sd = accumarray(g, D.rpm_loss, [], @(v) std(v,'omitnan'));
    f1 = figure('Name','S4'); errorbar(au, mu, sd, 'o-'); grid on;
    set(gca,'XScale','log'); xlabel('\alpha (rad/s^2)'); ylabel('rpm ที่เกิด Loss Step');
    title(sprintf('Acceleration vs Loss Step (%s)', D.mode(1)));
    exportgraphics(f1, base + ".png");

  otherwise
    disp(T);
end
fprintf('บันทึกกราฟไว้ที่ %s*.png\n', base);
end

function [mu, sd] = bymode(T, col, modes)
mu = nan(1,numel(modes)); sd = mu;
for i = 1:numel(modes)
    v = T.(col)(T.mode==modes(i));
    mu(i) = mean(v,'omitnan'); sd(i) = std(v,'omitnan');
end
end

function x = pick(tr, cond)
x = [];
for i = 1:numel(tr)
    s = tr{i}; s.mode = string(s.mode);
    if cond(s), x = s; return; end
end
end
