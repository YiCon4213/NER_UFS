import numpy as np
import pandas as pd
import rasterio
import os
from tqdm import tqdm
import time

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, cohen_kappa_score, roc_auc_score
from sklearn.model_selection import train_test_split
from pyproj import Transformer
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

# =========================
# 数据预处理
# =========================
def replace_invalid_values(array, nodata_value=-3.4028235e+38, valid_min=0.0, valid_max=1.0):
    arr = array.astype(np.float32)
    arr[arr == nodata_value] = np.nan
    arr[(arr < valid_min) | (arr > valid_max)] = np.nan
    return arr


def dataset_unit(year, include_nlp):
    AI_path = f'F:\\数据\\GZ_data\\AI\\ai_{year}.tif'
    FVC_path = f'F:\\数据\\GZ_data\\FVC\\FVC_{year}.tif'
    ISP_path = f'F:\\数据\\GZ_data\\ISP\\ISP_{year}.tif'
    LST_path = f'F:\\数据\\GZ_data\\LST\\LST_{year}.tif'
    LULC_path = f'F:\\数据\\GZ_data\\LUCC\\LUCC_{year}.tif'
    PRE_path = f'F:\\数据\\GZ_data\\PRE\\qx_{year}.tif'
    SHDI_path = f'F:\\数据\\GZ_data\\SHDI\\SHDI_{year}.tif'
    SWR_path = f'F:\\数据\\GZ_data\\SWR\\SWR_{year}.tif'

    if include_nlp:
        point_path = f'F:\\数据\\GZ_data\\nlp_all_point\\zpoint_{year}.tif'
    else:
        point_path = f'F:\\数据\\GZ_data\\flood_point\\zpoint_{year}.tif'

    Elevation_path = f'F:\\数据\\GZ_data\\DEM\\DEM.tif'
    lithology_path = f'F:\\数据\\GZ_data\\lithology\\lithology.tif'
    Slope_path = f'F:\\数据\\GZ_data\\Slope\\Slope.tif'
    SR_path = f'F:\\数据\\GZ_data\\SR\\SR.tif'



    with rasterio.open(AI_path) as src:
        rows, cols = src.height, src.width
        transform = src.transform
        crs = src.crs  # 当前投影
        AI = src.read(1)

    # 生成投影坐标
    xs, ys = np.meshgrid(np.arange(cols), np.arange(rows))
    proj_x, proj_y = rasterio.transform.xy(transform, ys, xs)

    proj_x = np.array(proj_x).flatten()
    proj_y = np.array(proj_y).flatten()
    transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    lon, lat = transformer.transform(proj_x, proj_y)




    # ===== 读取变量 =====
    AI = replace_invalid_values(AI.flatten())
    FVC = replace_invalid_values(rasterio.open(FVC_path).read(1).flatten())
    ISP = replace_invalid_values(rasterio.open(ISP_path).read(1).flatten())
    LST = replace_invalid_values(rasterio.open(LST_path).read(1).flatten())
    LULC = replace_invalid_values(rasterio.open(LULC_path).read(1).flatten())
    PRE = replace_invalid_values(rasterio.open(PRE_path).read(1).flatten())
    SHDI = replace_invalid_values(rasterio.open(SHDI_path).read(1).flatten())
    SWR = replace_invalid_values(rasterio.open(SWR_path).read(1).flatten())

    # ⚠️ Target 单独处理（关键修复）
    point = rasterio.open(point_path).read(1).flatten().astype(np.float32)
    point[point == -128] = np.nan

    Elevation = replace_invalid_values(rasterio.open(Elevation_path).read(1).flatten())
    lithology = replace_invalid_values(rasterio.open(lithology_path).read(1).flatten())
    Slope = replace_invalid_values(rasterio.open(Slope_path).read(1).flatten())
    SR = replace_invalid_values(rasterio.open(SR_path).read(1).flatten())

    data = pd.DataFrame({
        'lon': lon,
        'lat': lat,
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
        'Year': year
    })
    # mask = data.isnull().any(axis=1)

    data = data.dropna()

    return data


# =========================
# 模型定义
# =========================
def get_models():
    return {
        "RF": RandomForestClassifier(n_estimators=215, max_depth=12,min_samples_split=5,max_features="log2", random_state=42),
        "XGB": XGBClassifier(n_estimators=200, max_depth=6, eval_metric='logloss', random_state=42),
        "LGBM": LGBMClassifier(n_estimators=200, random_state=42),
        "GBDT": GradientBoostingClassifier(n_estimators=200, random_state=42)
    }


# =========================
# 评估
# =========================
def train_and_evaluate(models, X_train, y_train, X_test, y_test):
    results = {}

    y_train = (y_train + 1) / 2
    y_test = (y_test + 1) / 2

    for name, model in models.items():
        model.fit(X_train, y_train)

        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]

        results[name] = {
            "oa_test":accuracy_score(y_test, y_pred),
            "kappa": cohen_kappa_score(y_test, y_pred),
            "auc": roc_auc_score(y_test, y_prob)
        }

    return results


# =========================
# 主训练函数
# =========================
def train_all(nlp_all_data, non_all_data):
    save_dir = r'F:\数据\GZ_data\result31'
    os.makedirs(save_dir, exist_ok=True)
    result_summary = []

    for i in tqdm(range(1000), desc="Running experiments"):
        # seed = random.randint(0, 999999)
        seed = int(time.time() * 1000) % (2 ** 32 - 1)

        nlp_samples = []
        non_samples = []

        for year in range(2014, 2024):
            data_nlp = nlp_all_data[year]
            data_non = non_all_data[year]

            for data, container in [(data_nlp, nlp_samples), (data_non, non_samples)]:
                pos = data[data['Target'] == 1]
                neg = data[data['Target'] == -1]
                n = min(len(pos), len(neg))

                if n == 0:
                    continue

                pos = pos.sample(n=n, random_state=seed)
                neg = neg.sample(n=n, random_state=seed)

                container.append(pd.concat([pos, neg]))

        if len(nlp_samples) == 0 or len(non_samples) == 0:
            print("⚠️ 跳过：无有效样本")
            continue

        nlp_df = pd.concat(nlp_samples)
        non_df = pd.concat(non_samples)

        # 特征（去掉 lon/lat）
        X_non = non_df.drop(columns=['Target', 'Year', 'lon', 'lat'])
        y_non = non_df['Target']

        X_train_non, X_test, y_train_non, y_test = train_test_split(
            X_non, y_non, test_size=0.3, random_state=seed
        )

        X_nlp = nlp_df.drop(columns=['Target', 'Year', 'lon', 'lat'])
        y_nlp = nlp_df['Target']

        X_train_nlp, _, y_train_nlp, _ = train_test_split(
            X_nlp, y_nlp, test_size=0.3, random_state=seed
        )

        models = get_models()

        res_non = train_and_evaluate(models, X_train_non, y_train_non, X_test, y_test)
        res_nlp = train_and_evaluate(models, X_train_nlp, y_train_nlp, X_test, y_test)

        row = {"iter": i}

        for m in models.keys():
            row[f"{m}_non_auc"] = res_non[m]['auc']
            row[f"{m}_non_kappa"] = res_non[m]['kappa']
            row[f"{m}_non_oa"] = res_non[m]['oa_test']
            row[f"{m}_nlp_auc"] = res_nlp[m]['auc']
            row[f"{m}_nlp_kappa"] = res_nlp[m]['kappa']
            row[f"{m}_nlp_oa"] = res_nlp[m]['oa_test']

        result_summary.append(row)

        # 保存优秀模型
        if res_nlp["RF"]['kappa'] > 0.85 and res_nlp["RF"]['auc'] > 0.91:
            # joblib.dump(models["RF"], os.path.join(save_dir, f"model_{i}.joblib"))
            nlp_df.to_csv(os.path.join(save_dir, f"samples_{i}.csv"), index=False)

    pd.DataFrame(result_summary).to_csv(
        r'F:\数据\GZ_data\result31\all_models_result.csv', index=False
    )


# =========================
# 主程序
# =========================
if __name__ == "__main__":
    nlp_all = {}
    non_all = {}


    for year in tqdm(range(2014, 2024), desc="Loading data"):
        nlp_all[year] = dataset_unit(year, True)
        non_all[year] = dataset_unit(year, False)

    train_all(nlp_all, non_all)