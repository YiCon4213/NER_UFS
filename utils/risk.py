import glob
import random
import os
import joblib
import numpy as np
import pandas as pd
from SSCubeUtilities import riskFunMax
from osgeo import gdal
import rasterio
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, cohen_kappa_score, roc_auc_score
from sklearn.utils import shuffle
from sklearn.model_selection import train_test_split
from tqdm import tqdm
from collections import defaultdict



random.seed(42)
np.random.seed(42)
def replace_invalid_values(array, invalid_value):
    """
    将无效值替换为 NaN
    """
    array = array.astype(float)
    array[array == invalid_value] = np.nan
    return array
def dataset_unit(year, include_nlp):
    """
    读取遥感数据并处理无效值
    """
    # 定义文件路径（动态因子）
    AI_path = f'F:\\数据\\GZ_data\\AI\\ai_{year}.tif'
    FVC_path = f'F:\\数据\\GZ_data\\FVC\\FVC_{year}.tif'
    ISP_path = f'F:\\数据\\GZ_data\\ISP\\ISP_{year}.tif'
    LST_path = f'F:\\数据\\GZ_data\\LST\\LST_{year}.tif'
    LULC_path = f'F:\\数据\\GZ_data\\LULC\\LUCC_{year}.tif'
    PRE_path = f'F:\\数据\\GZ_data\\PRE\\qx_{year}.tif'
    SHDI_path = f'F:\\数据\\GZ_data\\SHDI\\SHDI_{year}.tif'
    SWR_path = f'F:\\数据\\GZ_data\\SWR\\SWR_{year}.tif'
    # point_path = f'F:\\数据\\GZ_data\\nlp_all_point\\zpoint_{year}.tif'
    # 根据参数决定是否加载NLP point
    if include_nlp:
        point_path = f'F:\\数据\\GZ_data\\nlp_all_point\\zpoint_{year}.tif'
    else:
        point_path = f'F:\\数据\\GZ_data\\flood_point\\zpoint_{year}.tif'


    # 静态因子路径（不随年份变化）
    Elevation_path = f'F:\\数据\\GZ_data\\DEM\\DEM.tif'
    lithology_path = f'F:\\数据\\GZ_data\\lithology\\lithology.tif'
    Slope_path = f'F:\\数据\\GZ_data\\Slope\\Slope.tif'
    SR_path = f'F:\\数据\\GZ_data\\SR\\SR.tif'

    with rasterio.open(AI_path) as src:
        rows, cols = src.height, src.width
        AI = src.read(1)  # 读取第1个波段


    # 读取数据并替换无效值
    AI = replace_invalid_values(AI.flatten(), -340000000)
    FVC = replace_invalid_values(rasterio.open(FVC_path).read(1).flatten(), -34000000)
    ISP = replace_invalid_values(rasterio.open(ISP_path).read(1).flatten(), -3400000000)
    LST = replace_invalid_values(rasterio.open(LST_path).read(1).flatten(), -3400000000)
    LULC = replace_invalid_values(rasterio.open(LULC_path).read(1).flatten(), -3400000000)
    PRE = replace_invalid_values(rasterio.open(PRE_path).read(1).flatten(), -3400000000)
    SHDI = replace_invalid_values(rasterio.open(SHDI_path).read(1).flatten(), -3400000000)
    SWR = replace_invalid_values(rasterio.open(SWR_path).read(1).flatten(), -3400000000)
    point = replace_invalid_values(rasterio.open(point_path).read(1).flatten(), -128)

    # 读取静态因子数据
    Elevation = replace_invalid_values(rasterio.open(Elevation_path).read(1).flatten(), -34000000)
    lithology = replace_invalid_values(rasterio.open(lithology_path).read(1).flatten(), -3400000000)
    Slope = replace_invalid_values(rasterio.open(Slope_path).read(1).flatten(), -3400000000)
    SR = replace_invalid_values(rasterio.open(SR_path).read(1).flatten(), -3400000000)

    data = pd.DataFrame({
        'AI': AI,
        'Elevation': Elevation,
        'FVC': FVC,
        'ISP': ISP,
        'Lithology': lithology,
        'LST': LST,
        'LULC': LULC,
        'PRE': PRE,
        'SHDI': SHDI,
        'Slope': Slope,
        'SR': SR,
        'SWR': SWR,
        'Target': point,
        'Year': year  # 添加年份列
    })

    # 删除包含缺失值的行
    mask = data.isnull().any(axis=1)
    indices = np.arange(len(mask))[~mask]  # 记录有效值的索引
    data = data.dropna()  # 删除缺失值
    return data, (rows, cols), indices


def risk(nlp_all_data):
    """
    训练随机森林模型并生成风险图层
    """

    model_dir = r'F:\数据\GZ_data\result'
    pattern = os.path.join(model_dir, 'model_*.joblib')
    model_files = glob.glob(pattern)
    print(f'找到 {len(model_files)} 个模型文件：')
    for fp in model_files:
        print('  ', os.path.basename(fp))

    # 如果文件按数字顺序命名（例如 model_1.joblib, model_2.joblib …），
    # 可以对文件名进行排序：
    model_files = sorted(model_files, key=lambda x: int(os.path.splitext(os.path.basename(x))[0].split('_')[-1]))
    for fp in model_files:
        model_name = os.path.splitext(os.path.basename(fp))[0]
        print(f'\n正在加载 {model_name} ...')
        model = joblib.load(fp)
        sum_risk = None
        count_valid = None
        raster_meta = None  # 用于保存写出平均值时的 crs、transform 等

        for year_idx in range(len(nlp_all_data)):
            year = 2014 + year_idx
            data, shape, indices = nlp_all_data[year_idx]

            # 使用当前年份的数据计算风险值
            year_data = data[data['Year'] == year].copy()
            if year_data.empty:
                # 这个年份没有数据，跳过
                continue
            # 第一次遇到有效年份时，初始化 sum_risk、count_valid 以及读取 raster_meta
            if sum_risk is None:
                rows, cols = shape
                sum_risk = np.zeros((rows, cols), dtype='float64')
                count_valid = np.zeros((rows, cols), dtype='int32')
                raster_path = rf'F:\数据\GZ_data\nlp_all_point\zpoint_{year}.tif'
                with rasterio.open(raster_path) as src:
                    raster_meta = src.meta.copy()
                    raster_meta.update({
                    'dtype': 'float32',
                    'count': 1,
                    'nodata': -9999,
                })  # 确保输出的是单波段 GeoTIFF
            # 计算风险值（概率）
            # 假设 year_data 的所有特征列是除了最后两列 ['Target','Year'] 之外的所有列
            X_feat = year_data.iloc[:, :-2].values  # 保证这一块与你原来代码一致
            proba = model.predict_proba(X_feat)  # shape = (n_samples, 2)，正类概率在索引 1
            risk1 = proba[:, 1]

            # 将一维的风险值映射回栅格矩阵
            # 1. 用一个一维数组全填 NaN
            one_year_risk = np.full((shape[0] * shape[1],), np.nan, dtype='float32')
            # 2. 只给有效像素位置填上预测值
            one_year_risk[indices] = risk1
            # 3. 重塑为 (rows, cols)
            one_year_risk = one_year_risk.reshape(shape)

            # 将这一年的风险累加到 sum_risk，并更新 count_valid
            valid_mask = ~np.isnan(one_year_risk)
            sum_risk[valid_mask] += one_year_risk[valid_mask]
            count_valid[valid_mask] += 1
            print(f'  年份 {year} 计算完毕，加入累加。')
        # ===== 全部年份遍历结束 =====
        if sum_risk is None:
            # 如果没有任何年份有数据，就跳过当前模型
            print(f'  模型 {model_name} 在所有年份都没有可预测数据，跳过写出。')
            continue
        # 计算平均风险：sum_risk / count_valid；对于 count_valid == 0 的像素，仍然保持为 NaN
        with np.errstate(invalid='ignore', divide='ignore'):
            mean_risk = sum_risk / count_valid
        # 将所有 count_valid 为 0 的地方也设成 nodata（保持 NaN，即写入 tif 会写 nodata）
        mean_risk[count_valid == 0] = np.nan
        # 把平均风险矩阵转成 float32（与 raster_meta 中 dtype 保持一致），其他地方保持 NaN
        mean_risk = mean_risk.astype('float32')
        # 写出这个模型在所有年份上的平均风险图（GeoTIFF）
        out_path = os.path.join(model_dir, f'nlp_risk_mean_{model_name}.tif')
        with rasterio.open(out_path, 'w', **raster_meta) as dst:
            dst.write(mean_risk, 1)
        print(f'  模型 {model_name} 的平均风险图已保存到：{out_path}')

if __name__ == "__main__":
    # 读取所有年份的数据
    all_data = []
    for year in tqdm(range(2014, 2024), desc="Loading data for each year"):
        data, shape, indices = dataset_unit(year, include_nlp=True)
        all_data.append((data, shape, indices))
    # 训练模型并生成风险图层
    risk(all_data)
