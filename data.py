import os
import pandas as pd


def clean(csv_path="002594.csv", output="output"):
    """读取股票数据并进行数据清洗，返回清洗后的数据"""

    df = pd.read_csv(csv_path, encoding="utf-8")

    # 去除完全空的行
    df = df.dropna(how="all")

    key_cols = ["日期", "开盘价", "最高价", "最低价", "收盘价", "成交量"]
    for col in key_cols:
        if col in df.columns:
            #转换为数字,无法转换就NaN
            df[col] = pd.to_numeric(df[col], errors="coerce")
    #对NaN进行前后填充
    df[key_cols] = df[key_cols].fillna(method="ffill").fillna(method="bfill")
    df = df[(df["成交量"] > 0) & (df["收盘价"] > 0)]

    df = df.sort_values(by="日期").reset_index(drop=True)

    os.makedirs(output, exist_ok=True)
    path = os.path.join(output, "002594_clean.csv")
    df.to_csv(path, encoding="utf-8", index=False)
    print("预处理完成，清洗后数据保存在:", path)
    return df


if __name__ == "__main__":
    clean()