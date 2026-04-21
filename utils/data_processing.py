# 2. 建筑数据再处理，建筑数据需要定义投影，重分类，区域统计，然后再将数据重分类好。100m
# 代码1：定义投影，区域统计，重分类

import arcpy
import os
import numpy

arcpy.env.overwriteOutput = True
arcpy.CheckOutExtension('Spatial')  #权限检查

input_ph = r"F:\数据\数据3\inputdata"
out_ph = r"F:\数据\数据3\o3"
out_ph2 = r"F:\数据\数据3\o4"
result = r"F:\数据\数据3\result"
clip_ph = r"F:\work\广州shp\广州市.shp"
snap_ph2 = r"F:\数据\ISP\GAIA2022ygaaa.tif"

for d in [out_ph, out_ph2,result]:
    if not os.path.isdir(d):
        os.makedirs(d)


arcpy.env.workspace = input_ph  #设置工作空间
arcpy.env.parallelProcessingFactor = 0
tif_file_list = arcpy.ListRasters("*", "tif")
if not tif_file_list:
    raise RuntimeError(f"在 {input_ph} 找不到任何 .tif 文件，请检查路径和后缀。")


for ras in tif_file_list:
    try:
        # print(ras)
        # outname = os.path.join(out_ph, name)  #重采样后的输出路径
        # outname2 = os.path.join(out_ph2, name)  #掩膜提取后的输出路径
        # # print(outname)
        base = os.path.basename(ras).split('.')[0] + "Clip.tif"
        # print(name)   #打印信息查看调试结果，获取到的是XXX.tif的形式


        # 1裁剪
        mem_clip = os.path.join(out_ph, base)
        result1 = arcpy.management.Clip(ras, "112.953161025361 22.5628032100002 114.054545835222 23.9359662655308",
                              mem_clip, clip_ph, "-99999",
                              "ClippingGeometry", "MAINTAIN_EXTENT")
        # 2投影
        mem_proj = os.path.join(out_ph2, base)
        result2 = arcpy.management.ProjectRaster(result1,mem_proj,
                                       'PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
                                       "BILINEAR", "30 30",  None, None,
                                       'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]',
                                       "NO_VERTICAL")
        # 删除中的裁剪结果
        if arcpy.Exists(result1):
            arcpy.management.Delete(result1)

        #3聚合
        mem_agg = os.path.join(out_ph, base)
        agg_ras = arcpy.sa.Aggregate(result2, 3, "MEAN", "TRUNCATE", "DATA")
        agg_ras.save(mem_agg)
        # 删除内存中的投影结果
        if arcpy.Exists(result2):
            arcpy.management.Delete(result2)
        # 4重采样
        res_out = os.path.join(out_ph2, base)
        result4 = arcpy.management.Resample(mem_agg, res_out, "30 30","BILINEAR")

        # 5按掩膜提取
        final_out = os.path.join(result, base)

        out_raster = arcpy.sa.ExtractByMask(res_out, snap_ph2, "INSIDE",
                                            '698782.284348667 2496437.2906941 814139.287259395 2650501.96538084 PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]')
        out_raster.save(final_out)
        # 删除中间的聚合结果（如果不再需要的话）
        if arcpy.Exists(mem_agg):
            arcpy.management.Delete(mem_agg)
        print(ras + "is OK!")
    except Exception as e:
        print(f"!!! 处理 {ras} 时发生错误: {e}")
        continue
# 释放 Spatial Analyst 扩展
arcpy.CheckInExtension("Spatial")
print("全部文件已处理完毕。")



# output_raster = arcpy.sa.RasterCalculator('Con(IsNull("conisn_raste_MNDWI_2010"), FocalStatistics("conisn_raste_MNDWI_2010", NbrRectangle(5,5, "CELL"), "MEAN"), "conisn_raste_MNDWI_2010") '); output_raster.save(r"c:\Users\administrator\Desktop\work\myproject2\myproject2.gdb\conisn_raste_MNDWI_2010_2")