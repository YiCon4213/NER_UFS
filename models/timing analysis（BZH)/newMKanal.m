clear
clc
[a,R] = geotiffread('D:\桌面\work\时序\p_y2000.tif');
info  = geotiffinfo('D:\桌面\work\时序\p_y2000.tif');
CityID = imread('D:\桌面\work\时序\p_y2000.tif');
[m1,n1] = size(CityID);
rowCol = zeros(m1*n1,2);
for i = 1:m1
    rowCol((i-1)*n1+1:i*n1,1)=i;
    rowCol((i-1)*n1+1:i*n1,2)=1:1:n1;
end

beta = imread('D:\桌面\work\时序\result\beta_p.tif');        beta= double(reshape(beta',m1*n1,1));
hurst = imread('D:\桌面\work\时序\result\Hurstp.tif'); hurst= double(reshape(hurst',m1*n1,1));
Zs = imread('D:\桌面\work\时序\result\Zc_p.tif');             Zs= double(reshape(Zs',m1*n1,1));
% CityID= double(reshape(CityID',m1*n1,1));
%清除数据与赋值
%                       12    3     4    5          6                     7
sumData = [rowCol,beta,hurst,Zs,nan(length(beta),1),nan(length(beta),1)];
sumData(sumData(:,3) > 1  | sumData(:,3) < -1,:)=[]; 
sumData(sumData(:,4) > 10 | sumData(:,4) < -10,:)=[]; 
sumData(sumData(:,5) > 10 | sumData(:,5) < -10,:)=[]; 

beta = sumData(:,3);
hurst = sumData(:,4);
Zs = sumData(:,5);
Sen_MK =  sumData(:,6);
Sen_MK_hurst =  sumData(:,7);
% CityID =  sumData(:,8);

Sen_MK(beta >= 0.0001 & Zs >= 1.96,:)=1;
Sen_MK(beta >= 0.0001 & Zs >= -1.96 & Zs < 1.96,:)=2;
Sen_MK(beta >=-0.0001 & beta < 0.0001,:)=3;
Sen_MK(beta < -0.0001 & Zs >= -1.96 & Zs < 1.96,:)=4;
Sen_MK(beta < -0.0001 & Zs < -1.96,:)=5;

aaa2 = [];
for iii = 1:5
    aaa1 = sum(Sen_MK == iii)*100/length(Sen_MK);
    aaa2 = [aaa2,aaa1];
end
aaa2
% 
% bbb3 = [];
% for cityIDx = 1:11
%     Sen_MK1 = Sen_MK;
%     Sen_MK1(CityID~= cityIDx,:) = [];
%     bbb2 = [];
%     for iii = 1:5
%         bbb1 = sum(Sen_MK1 == iii)*100/length(Sen_MK1);
%         bbb2 = [bbb2,bbb1];
%     end
%     bbb3 = [bbb3;bbb2];
% end
% bbb3

Sen_MK_hurst(hurst > 0.5 & beta >= 0.0001 & Zs >= 1.96,:)=1;
Sen_MK_hurst(hurst > 0.5 & beta >= 0.0001 & Zs >= -1.96 & Zs < 1.96,:)=2;
Sen_MK_hurst(hurst > 0.5 & beta >= -0.0001 & beta < 0.0001,:)=3;
Sen_MK_hurst(hurst > 0.5 & beta < -0.0001 & Zs >= -1.96 & Zs < 1.96,:)=4;
Sen_MK_hurst(hurst > 0.5 & beta < -0.0001 & Zs < -1.96,:)=5;
Sen_MK_hurst(hurst < 0.5,:)= 6;

ccc2 = [];
for iii = 1:6
    ccc1 = sum(Sen_MK_hurst == iii)*100/length(Sen_MK_hurst);
    ccc2 = [ccc2,ccc1];
end
ccc2
% 
% ddd3 = [];
% for cityIDx = 1:11
%     Sen_MK_hurst1 = Sen_MK_hurst;
%     Sen_MK_hurst1(CityID~= cityIDx,:) = [];
%     ddd2 = [];
%     for iii = 1:6
%         ddd1 = sum(Sen_MK_hurst1 == iii)*100/length(Sen_MK_hurst1);
%         ddd2 = [ddd2,ddd1];
%     end
%     ddd3 = [ddd3;ddd2];
% end
% ddd3

for kk = 3:4
    risk = nan(m1,n1);
    C = [sumData(:,1:2),Sen_MK,Sen_MK_hurst];
    risk1 = C(:,kk);
    for idx = 1:length(C)
        risk(C(idx,1),C(idx,2)) = risk1(idx);       
    end
    if kk == 3
        fileName1 = 'D:\桌面\work\时序\result\Sen_MK_p.tif';  
    else
        fileName1 = 'D:\桌面\work\时序\result\Sen_MK_hurst_p.tif';
    end
    geotiffwrite(fileName1,risk,R,'GeoKeyDirectoryTag',info.GeoTIFFTags.GeoKeyDirectoryTag)
end








