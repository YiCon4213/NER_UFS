clear
[aa,R]=geotiffread('D:\桌面\work\时序\p_y2000.tif');%数据的值与空间信息

info=geotiffinfo('D:\桌面\work\时序\p_y2000.tif');%空间参考消息

risksum=zeros(size(aa,1)*size(aa,2),10);      %依旧是尺寸，只是不同的表方式  n*m行 15列  值全为0    


for year=2014:1:2023

    filename=strcat('D:\桌面\work\时序\p_y',int2str(year),'.tif'); %拼接路径

    risk=importdata(filename); %打开数据

    risk=reshape(risk,size(risk,1)*size(risk,2),1);  % 数据降维

    risksum(:,year-2013)=risk;   % n*15    从1开始按年份顺序并入（后面的依旧为0）
end

hsum=zeros(size(aa,1),size(aa,2))-99;       %hsum里面都是负99，大小与aa相等

for kk=1:size(risksum,1) %循环行

    a=ceil(kk*100/size(risksum,1))  %用a来跟踪进度

    risk=risksum(kk,:);   % 1*15 提取kk行，前面是数值，后面是0

    risk(risk<0)=[];   %数组中有小于0的则删除

    if sum(isnan(risk)) > 0    %跳过存在空值行

        continue

    elseif isempty(risk)      %如果为空则跳过，最终结果为-99,这块代码是补充，有问题去掉

        continue

    elseif min(risk) == max(risk)    %全等    

        hsum(kk)=1;        %该数组对应行列号设置为1           

    else
        risk_cf=[];               %逐差列表，n-1个
        for i=1:length(risk)-1
            risk_cf1=risk(i+1)-risk(i);
            risk_cf=[risk_cf,risk_cf1];
        end
        M=[];   %从一个数到8个数的均值列表，n-1个
        for i=1:size(risk_cf,2)     %列数
            M1=mean(risk_cf(1:i));%均值
            M=[M,M1];
        end
        S=[];     %标准差，n-1个，第一个为0
        for i=1:size(risk_cf,2)
            S1=std(risk_cf(1:i))*sqrt((i-1)/i);
            S=[S,S1];
        end
        for i=1:size(risk_cf,2)    %计算累积离差以及极差，极差也是n-1，第一个为0
            for j=1:i
                der(j)=risk_cf(1,j)-M(1,i);
                cum=cumsum(der);
                RR(i)=max(cum)-min(cum);
            end
        end

        RS=S(2:size(risk_cf,2)).\RR(2:size(risk_cf,2));  %忽略第一个0/0就剩n-2个了
        T=[]; %计数，1到n-1
        for i=1:size(risk_cf,2)
            T1=i;
            T=[T,T1];
        end
        lag=T(2:size(risk_cf,2));    %2-14，共13个数字    变成n-2个数了          
        g=polyfit(log(lag/2),log(RS),1);  %返回次数为 n 的多项式 p(x) 的系数，该阶数是 y 中数据的最佳拟合（基于最小二乘指标）。p 中的系数按降幂排列，p 的长度为 n+1             
        H=g(1);    %H为曲线的斜率
        hsum(kk)=H;
        clear der
    end
end
geotiffwrite('D:\桌面\work\时序\result\Hurstp.tif',hsum,R,'GeoKeyDirectoryTag',info.GeoTIFFTags.GeoKeyDirectoryTag);










