function checkHand2
% Reconstruct pin positions from the Python joint angles in the x-z plane.
% All distances are in metres until the residuals are printed.
here = fileparts(mfilename('fullpath'));
cfg = jsondecode(fileread(fullfile(here,'..','ros2','gundam_hand_description','config','fingers.json')));
data = readtable(fullfile(here,'hand2.csv'),'TextType','string');
names = fieldnames(cfg);
assert(height(data)==101*numel(names))
for i=1:numel(names)
    f = cfg.(names{i});
    rows = data(data.finger==string(names{i}),:);
    assert(isequal(rows.sample,(0:100)') && all(diff(rows.travel_mm)>0))
    assert(abs(rows.mcp_deg(1))<1e-6 && abs(rows.travel_mm(end)-1000*f.travel)<1e-6)
    residual = zeros(height(rows),3);
    for k=1:height(rows)
        a = rows.mcp_deg(k);
        b = a + rows.pip_deg(k);
        c = b + rows.dip_deg(k);
        assert(abs(c-rows.sum_deg(k))<1e-6)
        P = rot(a)*f.P;
        B = P + rot(b)*f.B;
        C = P + rot(a)*f.C;
        Q = P + rot(b)*f.Q;
        D = Q + rot(c)*f.D;
        residual(k,:) = [norm(rot(a)*f.R-f.T)-f.closed_length-rows.travel_mm(k)/1000, ...
            norm(B-f.A)-f.link_pip, norm(D-C)-f.link_dip];
    end
    err = max(abs(residual),[],'all')*1000;
    fprintf('%s: %.3f degrees, largest closure error %.3g mm\n',names{i},rows.sum_deg(end),err)
    assert(err<1e-5,'Link closure failed')
end
end
function R=rot(a)
R = [cosd(a), sind(a); -sind(a), cosd(a)];
end
