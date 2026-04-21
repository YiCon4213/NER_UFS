import arcpy
import os

arcpy.env.overwriteOutput = False
arcpy.CheckOutExtension('Spatial')  #权限检查

input_ph = r"G:\2018"
out_ph = r"G:\o3_2018"
out_ph2 = r"G:\o4_2018"
snap_ph = r"F:\work\广州shp\广州市.shp"

arcpy.env.workspace = input_ph  #设置工作空间
arcpy.env.parallelProcessingFactor = 0
tif_file_list = arcpy.ListRasters("*", "tif")

for ras in tif_file_list:
    try:
        # print(ras)
        name = os.path.basename(ras).split('.')[0] + "Clip.tif"
        # print(name)   #打印信息查看调试结果，获取到的是XXX.tif的形式
        outname = os.path.join(out_ph, name)  #重采样后的输出路径
        outname2 = os.path.join(out_ph2, name)  #掩膜提取后的输出路径
        print(outname)
        result1 = arcpy.management.Clip(ras, "112.953161025361 22.5628032100002 114.054545835222 23.9359662655308",
                              outname, snap_ph, "-99999",
                              "ClippingGeometry", "MAINTAIN_EXTENT")
        result2 = arcpy.management.ProjectRaster(result1,outname2,
                                       'PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
                                       "BILINEAR", "90.3130581751431 90.3249696426713", None, None,
                                       'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]',
                                       "NO_VERTICAL")
        # result = arcpy.management.Resample(ras, outname, "30 30", "BILINEAR")  #栅格重采样
        if arcpy.Exists(result1):
            arcpy.management.Delete(result1)
        print(ras + "is OK!")

    except Exception as e:
        print(f"!!! 处理 {ras} 时发生错误: {e}")
        continue

        arcpy.management.ProjectRaster("conisn_raste14_Clip",
                                       r"C:\Users\Administrator\Desktop\数据处理工作\MyProject6\MyProject6.gdb\conisn_raste14_ProjectRaster",
                                       'PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
                                       "NEAREST", "30 30", None, None,
                                       'PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
                                       "NO_VERTICAL")


        # with arcpy.EnvManager(snapRaster=snap_ph):  #以snap_ph为范围，进行掩膜提取
        #     out_raster = arcpy.sa.ExtractByMask(result, snap_ph, "INSIDE",
        #                                         '536018.709402491 2385384.59921092 958098.951812572 2704728.94650121 PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]')
        #     out_raster.save(outname4)  #保持最终结果
# arcpy.management.ProjectRaster(result1, outname2,
#                                        'PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]',
#                                        "BILINEAR", "30 30", None, None,
#                                        'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]',
#                                        "NO_VERTICAL")


# with arcpy.EnvManager(snapRaster=snap_ph):
#     out_raster = arcpy.sa.ExtractByMask("FVC_2024_yga.tif", "GAIA2022ygaa.tif", "INSIDE", '535260.693582316 2378936.38617248 967921.599771733 2712160.61790612 PROJCS["WGS_1984_UTM_Zone_49N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",111.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]')