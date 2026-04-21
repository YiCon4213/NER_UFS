import random
import joblib
import numpy as np
import pandas as pd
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


def replace_invalid_values(array, nodata_value=-3.4028235e+38, valid_min=0.0, valid_max=1.0):
    """
    将无效值替换为 NaN，包括 nodata 值和超出 [valid_min, valid_max] 范围的值。
    """
    arr = array.astype(np.float32)
    # 标记 nodata
    arr[arr == nodata_value] = np.nan
    # 标记超出范围的值
    mask_outside = (arr < valid_min) | (arr > valid_max)
    arr[mask_outside] = np.nan
    return arr
def load_band(path, **kwargs):
    """
    读取栅格单波段并替换无效值。
    返回一维数组。
    """
    with rasterio.open(path) as src:
        band = src.read(1)
    return replace_invalid_values(band.flatten(), **kwargs)

def dataset_unit(year, include_nlp,
                 nodata_value=-3.4028235e+38,
                 valid_min=0.0,
                 valid_max=1.0):
    """
    读取遥感数据并处理无效值
    """
    base_path = r'F:\数据\GZ_data'
    # 动态因子列表
    dynamic_vars = ['AI', 'FVC', 'ISP', 'LST', 'LULC', 'PRE', 'SHDI', 'SWR']
    data = {}
    # 读取动态因子
    for var in dynamic_vars:
        path = f"{base_path}\\{var}\\{var}_{year}.tif"
        data[var] = load_band(path,
                                nodata_value=nodata_value,
                                valid_min=valid_min,
                                valid_max=valid_max)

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



def train_and_evaluate(model, X_train, y_train, X_test, y_test):
    """训练和评估模型"""
    # 将 -1 映射到 0，1 映射到 1
    y_train_mapped = (y_train + 1) / 2
    y_test_mapped = (y_test + 1) / 2

    model.fit(X_train, y_train_mapped)

    # 预测测试集
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    y_test_prob = model.predict_proba(X_test)[:, 1]
    y_train_prob = model.predict_proba(X_train)[:, 1]

    # 计算评估指标
    oa_test = accuracy_score(y_test_mapped, y_test_pred)
    kappa_test = cohen_kappa_score(y_test_mapped, y_test_pred)
    auc_test = roc_auc_score(y_test_mapped, y_test_prob)
    # 计算评估指标
    oa_train = accuracy_score(y_train_mapped, y_train_pred)
    kappa_train = cohen_kappa_score(y_train_mapped, y_train_pred)
    auc_train = roc_auc_score(y_train_mapped, y_train_prob)

    return oa_test, kappa_test, auc_test, oa_train, kappa_train, auc_train




def train_random_forest(nlp_all_data,non_nlp_all_data):
    """
    训练随机森林模型并生成风险图层
    """
    result_summary = []
    # i = 0
    # 按年份组织数据
    year_data1 = defaultdict(list)
    year_data2 = defaultdict(list)
    # nlp_all_data = []
    # non_nlp_all_data = []
    for data, shape, indices in nlp_all_data:
        year = data['Year'].iloc[0]
        year_data1[year].append((data, shape, indices))
    for data, shape, indices in non_nlp_all_data:
        year = data['Year'].iloc[0]
        year_data2[year].append((data, shape, indices))

    # 进行1000次实验

    for i in tqdm(range(1000), desc="Running experiments"):
        nlp_all_samples = []
        seed = random.randint(0, 2 ** 32 - 1)
        for year in range(2014, 2024):
            data, shape, indices = year_data1[year][0]
            # 获取当前年份的正负样本
            pos_samples = data[data['Target'] == 1]
            neg_samples = data[data['Target'] == -1]
            # 确保正负样本数量相同
            n_samples = min(len(pos_samples), len(neg_samples))
            pos_samples = pos_samples.sample(n=n_samples,seed=seed)
            neg_samples = neg_samples.sample(n=n_samples,seed=seed)
            # 合并正负样本
            balanced_data = pd.concat([pos_samples, neg_samples])
            nlp_all_samples.append(balanced_data)
        nlp_combined = pd.concat(nlp_all_samples)
        non_all_samples = []
        for year in range(2014, 2024):
            data, shape, indices = year_data2[year][0]
            # 获取当前年份的正负样本
            pos_samples = data[data['Target'] == 1]
            neg_samples = data[data['Target'] == -1]
            # 确保正负样本数量相同
            n_samples = min(len(pos_samples), len(neg_samples))
            pos_samples = pos_samples.sample(n=n_samples)
            neg_samples = neg_samples.sample(n=n_samples)
            # 合并正负样本
            balanced_data = pd.concat([pos_samples, neg_samples])
            non_all_samples.append(balanced_data)
        non_nlp_combined = pd.concat(non_all_samples)


        # 划分训练集和测试集 (70%训练，30%测试)
        X_non_nlp = non_nlp_combined.iloc[:, :-2]  # 排除Target和Year列
        y_non_nlp = non_nlp_combined['Target']
        X_train_non_nlp, X_test, y_train_non_nlp, y_test = train_test_split(
            X_non_nlp, y_non_nlp, test_size=0.3, random_state=seed
        )

        # 只使用训练集部分（与non_nlp相同的比例）
        X_nlp = nlp_combined.iloc[:, :-2]
        y_nlp = nlp_combined['Target']
        X_train_nlp, _, y_train_nlp, _ = train_test_split(
            X_nlp, y_nlp, test_size=0.3, random_state=seed
        )

        model = RandomForestClassifier(
            n_estimators=215,
            max_depth=12,
            min_samples_split=5,
            max_features="log2",
            random_state=42
        )
        oa_non_nlp, kappa_non_nlp, auc_non_nlp,oa_non_nlp2, kappa_non_nlp2, auc_non_nlp2 = train_and_evaluate(
            model, X_train_non_nlp, y_train_non_nlp, X_test, y_test
        )
        oa_nlp, kappa_nlp, auc_nlp,oa_nlp2, kappa_nlp2, auc_nlp2 = train_and_evaluate(
            model, X_train_nlp, y_train_nlp, X_test, y_test
        )
        result_summary.append([i, oa_non_nlp, kappa_non_nlp, auc_non_nlp,oa_non_nlp2, kappa_non_nlp2, auc_non_nlp2, oa_nlp, kappa_nlp, auc_nlp,oa_nlp2, kappa_nlp2, auc_nlp2])
        print(f"Iteration {i}: Kappa1 = {kappa_nlp}, AUC1 = {auc_nlp},Kappa2 = {kappa_non_nlp}, AUC2 = {auc_non_nlp}")

        if kappa_nlp > 0.83 and auc_nlp > 0.9:
            # 保存模型
            save_path = f'F:\\数据\\GZ_data\\result\\model_{i}.joblib'
            joblib.dump(model, save_path)
            print(f'Model {i} saved to {save_path}')

        else:
            print(f'Model {i} not saved.')
        # 将结果保存到 CSV 文件
        result_df = pd.DataFrame(
            result_summary,
            columns=['Iteration', 'non_OA_test', 'non_Kappa_test', 'non_AUC_test', 'non_OA_train', 'non_Kappa_train', 'non_AUC_train', 'nlp_OA_test', 'nlp_Kappa_test', 'nlp_AUC_test', 'nlp_OA_train', 'nlp_Kappa_train', 'nlp_AUC_train']
        )
        result_df.to_csv(r'F:\数据\GZ_data\result\accuracy_RF.csv', index=False)


if __name__ == "__main__":
    # 读取所有年份的数据
    nlp_all_data = []
    non_all_data = []

    for year in tqdm(range(2014, 2024), desc="Loading data for each year"):
        data, shape, indices = dataset_unit(year, include_nlp=True)
        data2, shape2, indices2 = dataset_unit(year, include_nlp=False)

        nlp_all_data.append((data, shape, indices))
        non_all_data.append((data2, shape2, indices2))

    # 训练模型并生成风险图层
    train_random_forest(nlp_all_data,non_all_data)


