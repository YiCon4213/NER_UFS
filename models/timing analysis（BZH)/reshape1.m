function risk = reshape1(m1,n1,aa,risk1)
    risk = nan(m1,n1);
    C = [aa,risk1];
    for idx = 1:length(C)
        risk(C(idx,1),C(idx,2))=risk1(idx);       
    end
end