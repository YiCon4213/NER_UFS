
# 数据导出或在ARCGIS上面跑
import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
import os
import random
import rasterio
from pyproj import Transformer
import glob
import joblib
from sklearn.model_selection import train_test_split
import shap
import csv
from matplotlib.colors import LinearSegmentedColormap

seed = random.randint(0, 2 ** 32 - 1)
gold_red_cmap = LinearSegmentedColormap.from_list(
    "gold_red",
    ["#F5C542", "#D62728"]  # 金色 → 红色
)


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

    # ⚠️ Target 单独处理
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

    data = data.dropna()
    return data


def _save_array_stats(arr, path):
    """保存一维数组的基本统计信息"""
    arr = np.asarray(arr)
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['mean', 'std', 'min', 'max', 'count'])
        writer.writerow([np.nanmean(arr), np.nanstd(arr), np.nanmin(arr), np.nanmax(arr), arr.size])

def truncate_colormap(cmap_name, minval=0.2, maxval=0.8, n=256):
    cmap = plt.get_cmap(cmap_name)
    new_colors = cmap(np.linspace(minval, maxval, n))
    return LinearSegmentedColormap.from_list(
        f"{cmap_name}_trunc",
        new_colors
    )
def run_shap_analysis(model, df_sample, features, save_dir="F:/SHAP_results", dpi=300, n_waterfall=60):
    """
    提取SHAP值并将其与空间坐标结合，输出结果用于ArcGIS制图
    """
    os.makedirs(save_dir, exist_ok=True)

    # 分离坐标和特征
    X_sample = df_sample[features].copy()
    lon_lat = df_sample[['lon', 'lat']].copy()

    n_samples, n_features = X_sample.shape

    explainer = shap.TreeExplainer(model)
    raw_shap = explainer.shap_values(X_sample)
    shap_values = np.array(raw_shap)

    print("DEBUG: raw_shap type:", type(raw_shap), "np.shape:", shap_values.shape)

    try:
        pred = np.array(model.predict(X_sample))
    except Exception:
        pred = None

    final_shap = None

    # 处理多维 SHAP 数组（分类模型通常输出 3D 数组: samples x features x classes）
    if shap_values.ndim == 2:
        final_shap = shap_values
    elif shap_values.ndim == 3:
        a, b, c = shap_values.shape
        if a == n_samples and b == n_features:
            n_outputs = c
            if n_outputs == 1:
                final_shap = shap_values.squeeze(axis=2)
            else:
                chosen = 1 if n_outputs > 1 else 0  # 默认选取正类 (class 1)
                final_shap = shap_values[:, :, chosen]
        elif a != n_samples and b == n_samples and c == n_features:
            n_outputs = a
            if n_outputs == 1:
                final_shap = shap_values.squeeze(axis=0)
            else:
                chosen = 1 if n_outputs > 1 else 0
                final_shap = shap_values[chosen, :, :]
        else:
            axes_to_mean = tuple(i for i in range(shap_values.ndim) if i not in (0, shap_values.ndim - 1))
            final_shap = shap_values.mean(axis=axes_to_mean)
    else:
        axes_to_mean = tuple(i for i in range(shap_values.ndim) if i not in (0, shap_values.ndim - 1))
        final_shap = shap_values.mean(axis=axes_to_mean)

    if final_shap.shape != (n_samples, n_features):
        final_shap = final_shap.reshape((n_samples, n_features))

    shap_values_for_plot = final_shap

    # ==========================================
    # 新增核心功能：导出带有空间坐标的 SHAP 数据
    # ==========================================
    spatial_shap_df = lon_lat.copy()
    for i, feat in enumerate(features):
        # 保存 SHAP 值
        spatial_shap_df[f'SHAP_{feat}'] = shap_values_for_plot[:, i]
        # 保存原始特征值（方便 ArcGIS 里做二元映射，如 高SHAP+高降雨）
        spatial_shap_df[feat] = X_sample[feat].values

    csv_path = os.path.join(save_dir, "Spatial_SHAP_Values.csv")
    spatial_shap_df.to_csv(csv_path, index=False)
    print(f"✅ 包含坐标的 SHAP 结果已导出至 CSV: {csv_path}")

    # 可选：直接导出为 Shapefile
    try:
        gdf = gpd.GeoDataFrame(spatial_shap_df, geometry=gpd.points_from_xy(spatial_shap_df.lon, spatial_shap_df.lat),
                               crs="EPSG:4326")
        # Shapefile 列名限制 10 字符，缩写处理
        gdf_out = gdf.copy()
        gdf_out.columns = [c[:10] if c != 'geometry' else c for c in gdf_out.columns]
        shp_path = os.path.join(save_dir, "Spatial_SHAP.shp")
        gdf_out.to_file(shp_path, driver='ESRI Shapefile', engine='pyogrio')
        print(f"✅ 包含坐标的 SHAP 结果已导出至 SHP: {shp_path}")
    except Exception as e:
        print(f"⚠️ 导出 Shapefile 失败 (可直接使用上面的 CSV 在 ArcGIS 中生成 XY 数据): {e}")

    # ---------- 绘图：全局条形图 ----------
    plt.figure(figsize=(8, 6))
    shap.summary_plot(
        shap_values_for_plot,
        features=X_sample,
        feature_names=X_sample.columns.tolist(),
        plot_type="bar",
        color="#D62728",
        show=False
    )
    plt.title("Global Feature Importance (Mean |SHAP value|)", fontsize=14)
    plt.tight_layout()
    plt.savefig(os.path.join(save_dir, "shap_summary_bar.png"), dpi=dpi)
    plt.close()

    # ---------- 绘图：全局点图 ----------
    plt.figure(figsize=(10, 6))
    shap.summary_plot(
        shap_values_for_plot,
        X_sample,
        cmap = truncate_colormap("YlGnBu", 0.2, 1) ,
        show=False
    )
    plt.title("SHAP Summary (Feature Impact Distribution)", fontsize=14)
    plt.tight_layout()
    plt.savefig(os.path.join(save_dir, "shap_summary_dot.png"), dpi=dpi)
    plt.close()

    # ---------- 随机点瀑布图 (只抽取指定的个数 n_waterfall) ----------
    # ---------- 随机点瀑布图 (只抽取指定的个数 n_waterfall) ----------
    np.random.seed(seed)
    n_waterfall = min(n_waterfall, X_sample.shape[0])
    rand_idx = np.random.choice(X_sample.index, size=n_waterfall, replace=False)

    # 安全提取 expected_value (适配多分类输出)
    base_val = explainer.expected_value
    if isinstance(base_val, (np.ndarray, list)):
        base_val = base_val[1] if len(base_val) > 1 else base_val[0]

    # 👇 新增：用于记录瀑布图样本坐标的列表
    waterfall_coords = []

    for i, idx in enumerate(rand_idx):
        # 👇 新增：获取当前样本的经纬度
        sample_lon = lon_lat.loc[idx, 'lon']
        sample_lat = lon_lat.loc[idx, 'lat']

        plot_filename = f"shap_waterfall_sample_{i + 1}_id{idx}.png"

        # 👇 新增：记录到列表
        waterfall_coords.append({
            'Sample_ID': idx,
            'Plot_Name': plot_filename,
            'Longitude': sample_lon,
            'Latitude': sample_lat
        })

        shap_expl = shap.Explanation(
            values=shap_values_for_plot[X_sample.index.get_loc(idx)],
            base_values=base_val,
            data=X_sample.loc[idx],
            feature_names=X_sample.columns
        )

        plt.figure(figsize=(7, 4))
        shap.plots.waterfall(shap_expl, show=False)
        plt.title(f"SHAP Waterfall Plot (Sample ID: {idx})", fontsize=12)
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, plot_filename), dpi=dpi)
        plt.close()

    # 👇 新增：将坐标导出为单独的 CSV 文件，方便你导入 ArcGIS 查找具体位置
    coords_df = pd.DataFrame(waterfall_coords)
    coords_csv_path = os.path.join(save_dir, "Waterfall_Sample_Coordinates.csv")
    coords_df.to_csv(coords_csv_path, index=False)
    print(f"✅ 成功绘制 {n_waterfall} 个瀑布图，其经纬度坐标已保存至: {coords_csv_path}")


    # 保存特征重要性 csv
    mean_abs_shap = np.abs(shap_values_for_plot).mean(axis=0)
    top_idx = np.argsort(-mean_abs_shap)
    top_feats = X_sample.columns[top_idx]

    feat_df = pd.DataFrame({
        'feature': X_sample.columns,
        'mean_abs_shap': mean_abs_shap
    }).sort_values('mean_abs_shap', ascending=False)
    feat_df.to_csv(os.path.join(save_dir, "feature_mean_abs_shap.csv"), index=False)

    for feat in top_feats[:5]:  # 只画前5个重要特征的依赖图，节省时间
        plt.figure(figsize=(6, 5))
        shap.dependence_plot(feat, shap_values_for_plot, X_sample, interaction_index=None, show=False)
        plt.title(f"Dependence Plot: {feat}", fontsize=12)
        plt.tight_layout()
        plt.savefig(os.path.join(save_dir, f"shap_dependence_{feat}.png"), dpi=dpi)
        plt.close()


def train_random_forest(df_all, model, features, model_name, sample_size=10000, output_csv="GWR_Input_Data.csv"):
    """
    数据预处理并送入SHAP分析
    """
    df_positive = df_all[df_all['Target'] == 1]
    df_negative = df_all[df_all['Target'] == -1]
    n_pos = min(len(df_negative), len(df_positive))
    n_neg = min(len(df_positive), len(df_negative))
    df_pos_sampled = df_positive.sample(n=n_pos, random_state=42)
    df_neg_sampled = df_negative.sample(n=n_neg, random_state=42)

    df_sampled = pd.concat([df_pos_sampled, df_neg_sampled]).sample(frac=1, random_state=42).reset_index(drop=True)

    print(
        f"    实际抽样结果: 正样本 {len(df_pos_sampled)} 个, 负样本 {len(df_neg_sampled)} 个, 共 {len(df_sampled)} 个点。")
    df_sampled.to_csv(output_csv, index=False)
    print(f"    抽样数据已导出至: {output_csv}")

    # 划分数据集 (注意这里传入完整 df_sampled，以保留 lon 和 lat)
    df_train, df_test = train_test_split(
        df_sampled, test_size=0.3, stratify=df_sampled['Target'], random_state=42
    )

    # 重新设置索引，防止后续 iloc 和 loc 索引错位
    df_test = df_test.reset_index(drop=True)

    print("测试集 shape:", df_test.shape)
    # 调用SHAP分析模块，传入带有坐标的df_test
    run_shap_analysis(model, df_test, features, save_dir=f"F:/SHAP_results/{model_name}", n_waterfall=60)


if __name__ == "__main__":
    model_dir = r'F:\数据\GZ_data\result30'
    pattern = os.path.join(model_dir, 'model_895.joblib')
    model_files = glob.glob(pattern)

    all_data_list = []
    for year in range(2014, 2024):
        all_data_list.append(dataset_unit(year, True))  # NLP 点
        # all_data_list.append(dataset_unit(year, False)) # 非 NLP 点

    df_all = pd.concat(all_data_list, ignore_index=True)
    features = ['AI', 'Elevation', 'FVC', 'ISP', 'Lithology', 'LST', 'LULC', 'PRE', 'SHDI', 'Slope', 'SR', 'SWR']

    for fp in model_files:
        model_name = os.path.splitext(os.path.basename(fp))[0]
        print(f'\n正在加载 {model_name} ...')
        model = joblib.load(fp)

        if hasattr(model, 'feature_names_in_'):
            print(f"模型所需的 12 个特征及顺序为: {model.feature_names_in_}")

        train_random_forest(df_all, model, features, model_name)

    print("✅ 局部 SHAP 空间映射及分析流程全部完成！")























