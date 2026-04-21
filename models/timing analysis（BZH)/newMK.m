clear
clc
[a,R] = geotiffread('D:\桌面\work\时序\p_y2000.tif');
info  = geotiffinfo('D:\桌面\work\时序\p_y2000.tif'); %读取空间参考
Elevation = imread('D:\桌面\work\时序\p_y2000.tif');  %读取图像返回数组   
[m1,n1] = size(Elevation);   %数组行列号

sumData = [];
for year = 2000:5:2020  %将每一年的数据都添加成一列
    data = imread(['D:\桌面\work\时序\p_y',num2str(year),'.tif']);
    data= double(reshape(data',m1*n1,1));
    sumData = [sumData,data];
end

rowCol = zeros(m1*n1,2);
for i = 1:m1 %行列设置，调整为第一列
    rowCol((i-1)*n1+1:i*n1,1)=i;
    rowCol((i-1)*n1+1:i*n1,2)=1:1:n1;
end
sumData = [rowCol,sumData];
sumData(isnan(sumData(:,end)),:)=[];  %清除数据，将最后一列（）为异常值的行删除
%创建4个空值的列
Zs = nan(length(sumData),1);
beta = nan(length(sumData),1);
UFk = nan(length(sumData),1);  %没统计
UBk = nan(length(sumData),1);  %没统计


for kkk = 1:length(sumData)
    a=ceil(kkk*100/length(sumData))  %这个是什么意思，用的是求整函数，但是结果没存啊，从1-100划分是吧，比列
    trendData = sumData(kkk,3:end); %提取每一个第3-end的行
    trendData(trendData<0 )=[];   %数组中有小于0的则删除
    trendData(isnan(trendData))=[];  %若这一列有空值则为空
    if(length(trendData)<2) %空
        Zs(kkk,:) = nan;
        beta(kkk,:) = nan;        
    else
        [Zs(kkk,:),beta(kkk,:),~,~]= MKTest(trendData,length(trendData));
    end
end

Zs2 = reshape1(m1,n1,sumData(:,1:2),Zs);
fileName1 = 'D:\桌面\work\时序\result\Zc_p.tif';     
geotiffwrite(fileName1,Zs2,R,'GeoKeyDirectoryTag',info.GeoTIFFTags.GeoKeyDirectoryTag)
beta2 = reshape1(m1,n1,sumData(:,1:2),beta);
fileName2 = 'D:\桌面\work\时序\result\beta_p.tif';     
geotiffwrite(fileName2,beta2,R,'GeoKeyDirectoryTag',info.GeoTIFFTags.GeoKeyDirectoryTag)


        
        
