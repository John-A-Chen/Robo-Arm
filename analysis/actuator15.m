%% Gundam Hand | Layout B, 15 mm case, 15 mm stroke, 50 N axial push
% Run this file in MATLAB R2024b. Base MATLAB only. Writes files beside this script.
% Edit the assumptions below. No automatic CAD changes, downloads or motor commands.
% The model reproduces the previous online hand comparison at drag50 = 0.
% Independent calculator form: https://www.vcalc.com/equation/?uuid=794a4738-01b1-11e4-b7aa-bc764e2038f2
% Use effective friction mu/cosd(30) for a 60 deg metric thread in that
% square-thread formula. This is a small-lead-angle approximation.
% Motor endpoints: https://www.pololu.com/product/5213 and /5211
% Geometry: Robo-Arm/cad/N20 actuator B/step and Hand-V4-final-B/source/common.py
% Current cutoff is a design assumption from drive_the_n20.html, not a motor rating.
% Run in a fresh workspace. Figures and data from other projects are left open.
out = fullfile(fileparts(mfilename('fullpath')), 'out');
if ~isfolder(out), mkdir(out); end
cfg.F = 50; cfg.mu = 0.15; cfg.muHi = 0.20; cfg.muLo = 0.10;
cfg.eta = 0.90;                  % spur mesh efficiency
cfg.drag50 = 2;                 % assumed N mm extra at nut at 50 N, linear with load
cfg.limit = 0.45;               % A proposed stop threshold
cfg.lead = 0.7; cfg.dm = 3.545; cfg.half = 30; % M4 x 0.7 single start
cfg.mod = 0.5; cfg.centre = 10.5; cfg.W = 15; cfg.travel = 15;
cfg.gap = 0.20; cfg.wall = 1.2; % per side for rotating gears
cfg.hexAF = 5.5; cfg.minRim = 1; % trial radial thickness at brass hex corner
cfg.I0 = .08; cfg.Is = .75; % both 12 V HPCB variants
motors = [5213 650 .67; 5211 1100 .39]; % ID, free rpm, extrapolated stall kgf cm
assert(cfg.F>0 && cfg.eta>0 && cfg.eta<=1 && cfg.drag50>=0)
assert(cfg.muLo<=cfg.mu && cfg.mu<=cfg.muHi && cfg.limit>cfg.I0 && cfg.limit<cfg.Is)
%% Width and stroke. Independent stations. Pin overhang and wires are excluded.
% STEP transverse motor bounds -6.495..6.495, PCB -6.1..6.1.
% Housing/lid -8.8..9.2, rear lug 15, through pin 20 overall.
% A 15 mm outer case needs a centred split or local relief on both sides.
Wmotor = 12.99;
motorWall = (cfg.W-Wmotor)/2-cfg.gap;
fprintf('Motor wall allowance %.3f mm/side. With %.1f mm walls need %.3f mm.\n',...
    motorWall,cfg.wall,Wmotor+2*(cfg.wall+cfg.gap))
fprintf('Existing flanged bush OD 9.5 and bearing OD 9.0, max gear OD %.2f mm.\n',cfg.W-2*(cfg.wall+cfg.gap))
% Actual channel x = 5.0 .. 21.2. Anti-rotation square nut length 2.2.
% Rear eye pin x=0. Moving eye centre 40 mm from tail. Nose x=40.3.
nutLength = 2.2; extra=(cfg.travel-14)/2;
left=5-extra; right=21.2+extra; closed=left+40; extended=closed+cfg.travel;
fprintf('Channel %.2f..%.2f, travel %.2f, pin span %.2f..%.2f mm\n',left,right,right-left-nutLength,closed,extended)
fprintf('Axial budgets: rear pin %.2f, bearing %.2f, eye to nose %.2f mm. Thread to far nut face >= %.2f mm before runout.\n',...
    left-2,24.4-right,closed-3.5-40.3,33.4-left)
assert(abs(right-left-nutLength-cfg.travel)<1e-8)
q=(0:.1:75)'; x=-5.06*cosd(q)+10.37*sind(q); y=5.06*sind(q)+10.37*cosd(q);
L=hypot(x+50.04,y-9); stroke=L-closed;
fprintf('0 to 75 deg uses %.3f mm. Nominal retract/extend reserves %.3f / %.3f mm.\n',rangeLocal(L),min(stroke),cfg.travel-max(stroke))
fprintf('15 mm at 45 closed would give %.4f mm at the straight stop.\n',min(L)-45)
fprintf('Absolute 15 mm case includes neither the 20 mm rear pin nor any protruding screw heads.\n')
%% Cross checks against previous hand calculator plus independent power screw equation
ref=cfg; ref.drag50=0; ref.mu=.15; ref.eta=.9; ref.F=50;
r=drive(ref,motors(1,:),20,22,ref.F,ref.mu);
assert(abs(r.v-4.65)<.01 && abs(r.I-.298)<.001 && abs(r.v0-6.894)<.002)
r60=drive(ref,motors(1,:),20,22,60,.15);
assert(abs(r60.v-4.20)<.01 && abs(r60.I-.341)<.001)
fprintf('Original comparison reproduced at 50 N: %.3f mm/s, %.3f A. 60 N: %.3f mm/s, %.3f A.\n',r.v,r.I,r60.v,r60.I)
fprintf('Calculator inputs: F %.1f N, dm %.3f mm, lead %.2f mm, effective mu %.6f\n',cfg.F,cfg.dm,cfg.lead,cfg.mu/cosd(cfg.half))
%% Same shaft centres, standard full-depth unshifted spur tooth approximations
% Search 17+ teeth. OD=m*(z+2), root diameter=m*(z-2.5).
% Neither rim nor OD proves fatigue, hub clearance, sourcing or print quality.
rows=[];
for j=1:size(motors,1)
 for pin=17:25
    gear=round(2*cfg.centre/cfg.mod)-pin;
    if gear<17 || abs((pin+gear)*cfg.mod/2-cfg.centre)>1e-8, continue; end
    od=cfg.mod*(max(pin,gear)+2);
    w=od+2*(cfg.wall+cfg.gap);
    rim=(cfg.mod*(gear-2.5)-cfg.hexAF/cosd(30))/2;
    a=drive(cfg,motors(j,:),pin,gear,cfg.F,cfg.mu);
    h=drive(cfg,motors(j,:),pin,gear,cfg.F,cfg.muHi);
    femax=cfg.F*(cfg.limit-cfg.I0)/(h.I-cfg.I0);
    ok=w<=cfg.W && rim>=cfg.minRim && h.I<cfg.limit && h.v>0 && motorWall>0 ...
        && min(stroke)>=0 && max(stroke)<=cfg.travel;
    rows(end+1,:)=[motors(j,1),pin,gear,w,rim,a.v0,a.v,a.I,h.v,h.I,femax,ok]; %#ok<SAGROW>
 end
end
names={'Motor','Pinion','NutGear','GearZone_mm','Rim_mm','Free_mm_s','Loaded_mm_s','Amps','HighMu_mm_s','HighMu_A','HighMuCutoff_N','Screen'};
tab=array2table(rows,'VariableNames',names);
tab.Screen=logical(tab.Screen);
tab=sortrows(tab,'Loaded_mm_s','descend');
writetable(tab,fullfile(out,'gear_sweep.csv'))
disp(tab(tab.Screen,:))
if ~any(tab.Screen), warning('No candidate clears the selected preliminary limits.'); end
%% Detailed comparison of steel 20 / printed 22 with proposed steel 22 / printed 20
% The printed and metal gears cannot physically be swapped. Both need their own bore.
a=drive(cfg,motors(1,:),22,20,cfg.F,cfg.mu);
b=drive(cfg,motors(1,:),20,22,cfg.F,cfg.mu);
h=drive(cfg,motors(1,:),22,20,cfg.F,cfg.muHi);
fprintf('22/20 screw %.3f + drag %.3f N mm, motor %.3f N mm, motor %.1f rpm.\n',a.T,a.drag,a.Tm,a.rpm)
fprintf('22/20 free %.3f mm/s, loaded %.3f mm/s at %.3f A, %.3f s for full stroke at load.\n',a.v0,a.v,a.I,cfg.travel/a.v)
fprintf('Speed gain free %.1f%% and at load %.1f%%. High friction %.3f mm/s, %.3f A.\n',100*(a.v0/b.v0-1),100*(a.v/b.v-1),h.v,h.I)
fprintf('High friction: maximum total extra drag at cutoff %.3f N mm at %.1f N.\n',...
 (cfg.limit-cfg.I0)/(cfg.Is-cfg.I0)*motors(1,3)*98.0665*cfg.eta/1.1-h.T,cfg.F)
fprintf('25%% stall current guideline %.4f A corresponds to %.2f N at nominal friction.\n',...
 .25*cfg.Is,cfg.F*(.25*cfg.Is-cfg.I0)/(a.I-cfg.I0))
% v = lead*rpm0/60 * k*(1-B*k), k=pinion/nut teeth
B=(a.T+a.drag)/(cfg.eta*motors(1,3)*98.0665);
fprintf('Continuous ratio optimum for this load %.3f, unconstrained speed ceiling %.3f mm/s.\n',1/(2*B),cfg.lead*motors(1,2)/60/(4*B))
fprintf('Preliminary short-push screening only. Gear availability, temperature, fit and life are unverified.\n')
%% Charts
loads=(0:0.25:65)'; colors=[.16 .29 .4; .01 .48 .41; .77 .32 .08];
fig=figure('Color','w','Position',[50 50 1160 790],'Visible','off');
tiledlayout(2,2,'TileSpacing','compact','Padding','compact')
for u=1:2
 nexttile; hold on
 for z=1:3
  pin=[20 22 22]; mu=[cfg.mu cfg.mu cfg.muHi];
  p=drive(cfg,motors(1,:),pin(z),42-pin(z),loads,mu(z));
  if u==1, ydata=p.v; ydata(p.I>=cfg.limit)=NaN; else, ydata=p.I; end
  plot(loads,ydata,'LineWidth',2.4,'Color',colors(z,:))
 end
 xline(cfg.F,':','HandleVisibility','off'); grid on; xlabel('Axial thrust (N)'); xlim([0 65])
 if u==1
  title('Speed below the current cutoff'); ylabel('Travel (mm/s)')
  legend('20 / 22 baseline','22 / 20 proposed','22 / 20 higher friction','Location','southwest')
 else
  title('Estimated motor current'); ylabel('Current (A)')
  yline(cfg.limit,'--','Cutoff'); yline(cfg.Is*.25,':','25% of stall');
 end
end
nexttile;plot(q,L,'LineWidth',2.4,'Color',colors(2,:));grid on;ylim([closed-1 extended+1])
yline(closed,'--','Retracted');yline(extended,'--','Extended');title('Index travel between mounting pins');xlabel('Curl (degrees)');ylabel('Pin distance (mm)')
nexttile;hold on
for z=1:2
 pin=[20 22]; mu=linspace(cfg.muLo,cfg.muHi,101);
 p=drive(cfg,motors(1,:),pin(z),42-pin(z),cfg.F,mu);
 plot(mu,p.v,'LineWidth',2.4,'Color',colors(z,:))
end
grid on; title(sprintf('Friction sensitivity at %.0f N',cfg.F));xlabel('Thread friction coefficient');ylabel('Travel (mm/s)');legend('20 / 22','22 / 20')
sgtitle('Gundam Hand   /   Layout B     â€¢     Pololu 5213   /   12 V     â€¢     Calculated short pushes','FontWeight','bold')
exportgraphics(fig,fullfile(out,'performance.png'),'Resolution',135)
if usejava('desktop'),set(fig,'Visible','on');end
function p=drive(c,m,pin,gear,F,mu)
 k=pin/gear; f=mu./cosd(c.half); leadAngle=atan(c.lead/(pi*c.dm));
 p.T=F.*(c.dm/2).*tan(leadAngle+atan(f)); % N mm
 check=F.*(c.dm/2).*(c.lead+pi*c.dm.*f)./(pi*c.dm-c.lead.*f);
 assert(all(abs(p.T-check)<1e-9,'all'))
 p.drag=c.drag50.*F/50; p.Tm=(p.T+p.drag).*k./c.eta;
 fraction=p.Tm./(98.0665*m(3)); p.rpm=m(2).*max(0,1-fraction);
 p.I=c.I0+(c.Is-c.I0).*fraction; % demand before limiting
 p.v0=m(2)*c.lead*k/60; p.v=p.rpm.*(c.lead*k/60);
 assert(all(F.*p.v<=p.Tm.*p.rpm*(2*pi/60)+1e-8,'all'))
end
function d=rangeLocal(v)
 d=max(v)-min(v);
end
