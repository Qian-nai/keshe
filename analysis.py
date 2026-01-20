import os
import pandas as pd
import matplotlib.pyplot as plt
from data import clean


# 中文
plt.rcParams["font.sans-serif"] = ["SimHei"]

#股票数据分析类----------------------------------------------------
class Analyzer:
    """股票数据分析类"""

    def __init__(self, csv_path="002594.csv", output="output"):
        self.csv_path = csv_path
        self.output = output    
        self.df_clean = None  
        os.makedirs(self.output, exist_ok=True)

    def get_clean_data(self):
        """如果还没有清洗数据，就先调用data"""
        if self.df_clean is None:
            self.df_clean = clean(self.csv_path, self.output)
        return self.df_clean

    # 分析一：基础统计分析---------------------------------------------------
    def analyze_basic(self):
        """分别分析收盘价、最高价、最低价、开盘价、成交量的平均值、最大值、最小值、标准差"""

        df = self.get_clean_data().copy()
        cols = ["收盘价", "最高价", "最低价", "开盘价", "成交量"]
        data = df[cols]
        result = {
            "指标": ["平均值", "最大值", "最小值", "标准差"],
        }
        for col in cols:
            col_values = data[col]
            result[col] = [
                col_values.mean(),
                col_values.max(),
                col_values.min(),
                col_values.std(),
            ]

        stats_df = pd.DataFrame(result)
        stats_df = stats_df.round(2)
        stats_path = os.path.join(self.output, "basic_stats.csv")
        stats_df.to_csv(stats_path, encoding="utf-8", index=False)
        
        print(stats_df)
        print("基础统计分析已完成，结果保存在:", stats_path)

    # 分析二：涨停及前5日成交量分析-----------------------------------------------
    def analyze_limit_up_volume(self, limit_threshold):
        """
        计算每日涨跌幅，找出涨停日，统计涨停前5个交易日的成交量"""
        df = self.get_clean_data().copy()

        # 计算涨跌幅 (当前值 − 上一个值) ÷ 上一个值
        df["涨跌幅(%)"] = df["收盘价"].pct_change() * 100

        # 标记涨跌幅大于等于 limit_threshold 9.5
        limit_mask = df["涨跌幅(%)"] >= limit_threshold

        # 涨跌幅日索引
        limit_indices = df[limit_mask].index
        records = []

        # 对每一个涨停日，统计它前 5 个交易成交量情况
        for idx in limit_indices:
            row = df.loc[idx]
            # 前 5 个交易日的行
            start_idx = max(0, idx - 5)
            prev_5 = df.loc[start_idx:idx - 1]
            if prev_5.empty:
                prev5_mean_vol = None
            else:
                prev5_mean_vol = prev_5["成交量"].mean()

            records.append({
                "日期": row["日期"],
                "收盘价": row["收盘价"],
                "涨跌幅(%)": row["涨跌幅(%)"],
                "当日成交量": row["成交量"],
                "前5日平均成交量": prev5_mean_vol,
            })

        result_df = pd.DataFrame(records)
        result_df = result_df.round(2)
        out_path = os.path.join(self.output, "limit_up_volume.csv")
        result_df.to_csv(out_path, encoding="utf-8", index=False)

       
        print(result_df)
        print("涨停及前5日成交量分析已完成，结果保存在:", out_path)

    # 分析三：均线金叉死叉分析-----------------------------------------------  
    #金叉:短期均线从下向上穿过长期均线，买入信号
    #死叉:短期均线从上向下穿过长期均线，卖出信号
    def analyze_average_cross(self, window_short=5, window_long=10):
        """
        计算收盘价的短期长期均线，并识别金叉、死叉信号
        第一个参数是短期均线天数，第二个参数是长期均线天数
        """

        df = self.get_clean_data().copy()

        # 计算短期和长期均线
        df["MA短期"] = df["收盘价"].rolling(window=window_short).mean()
        df["MA长期"] = df["收盘价"].rolling(window=window_long).mean()

        # 识别金叉/死叉
        signals = []
        prev_short = None
        prev_long = None

        for i, row in df.iterrows():
            ma_s = row["MA短期"]
            ma_l = row["MA长期"]
            signal = ""

            # 只有当前和前一天的均线都不是空，才判断金叉/死叉
            if (
                pd.notna(ma_s) and pd.notna(ma_l)
                and prev_short is not None and prev_long is not None
            ):
                # 昨天短期在长期下方，今天短期上穿长期 = 金叉
                if prev_short < prev_long and ma_s >= ma_l:
                    signal = "金叉"
                # 昨天短期在长期上方，今天短期下穿长期 = 死叉
                elif prev_short > prev_long and ma_s <= ma_l:
                    signal = "死叉"

            signals.append(signal)
            prev_short = ma_s
            prev_long = ma_l

        df["均线信号"] = signals

        # 只保留和均线相关的几列
        result_df = df[["日期", "收盘价", "MA短期", "MA长期", "均线信号"]]
        result_df = result_df.round(2)
        out_path = os.path.join(self.output, "moving_average_signals.csv")
        result_df.to_csv(out_path, encoding="utf-8", index=False)

        
        print(result_df.head())
        print("均线金叉死叉分析已完成，结果保存在:", out_path)

    # 分析四：日内振幅波动率分析-----------------------------------------------
    def analyze_volatility(self, low_threshold=2.0, high_threshold=5.0):
        """计算每个交易日的日内振幅，并按区间划分波动等级
		low_threshold: 低波动与中等波动的分界
		high_threshold: 中等波动与高波动的分界
        """

        df = self.get_clean_data().copy()

        # 计算日内振幅百分比
        df["日内振幅(%)"] = (df["最高价"] - df["最低价"]) / df["收盘价"] * 100

        # 根据振幅大小划分波动等级
        levels = []
        for amp in df["日内振幅(%)"]:
            if amp < low_threshold:
                levels.append("低波动")
            elif amp < high_threshold:
                levels.append("中等波动")
            else:
                levels.append("高波动")

        df["波动等级"] = levels

        # 只保留和波动相关的列
        result_df = df[["日期", "收盘价", "最高价", "最低价", "日内振幅(%)", "波动等级"]]
        result_df = result_df.round(2)
        out_path = os.path.join(self.output, "volatility_analysis.csv")
        result_df.to_csv(out_path, encoding="utf-8", index=False)

        
        print(result_df.head())
        print("日内振幅波动率分析已完成，结果保存在:", out_path)


#股票数据画图类----------------------------------------------------
class Draw:
    """负责画图的类"""

    def __init__(self, analyzer: Analyzer):
        self.analyzer = analyzer
        self.output = analyzer.output

#分析一画图----------------------------------------------------
    def plot_basic_stats_close(self):
        """画出收盘价的基础统计柱状图"""
        # 确保先有分析结果
        self.analyzer.analyze_basic()
        stats_path = os.path.join(self.output, "basic_stats.csv")
        stats_df = pd.read_csv(stats_path, encoding="utf-8")

        x = stats_df["指标"]
        y = stats_df["收盘价"]

        plt.figure(figsize=(8, 5))
        plt.bar(x, y, color="skyblue")
        plt.title("收盘价基础统计柱状图")
        plt.xlabel("统计指标")
        plt.ylabel("价格（元）")
        plt.tight_layout()
        out_path = os.path.join(self.output, "basic_stats_close.png")
        plt.savefig(out_path)
        plt.close()

#分析二画图----------------------------------------------------
    def plot_limit_up_volume_lines(self, limit_threshold, N):
        """画出疑似涨停日前后成交量对比折线图。第一个参数是涨停阈值，第二个参数是画图保留最近 N 条记录。"""
        # 确保先有分析结果
        self.analyzer.analyze_limit_up_volume(limit_threshold)
        csv_path = os.path.join(self.output, "limit_up_volume.csv")
        df = pd.read_csv(csv_path, encoding="utf-8")
        if df.empty:
            print("没有满足条件的涨停日，无法绘图。")
            return

        # 只保留最近的 N 条记录
        df = df.tail(N).reset_index(drop=True)

        x = range(len(df))
        x_labels = df["日期"].astype(str)
        y_today = df["当日成交量"]
        y_prev5 = df["前5日平均成交量"]

        plt.figure(figsize=(10, 5))
        plt.plot(x, y_today, marker="o", label="当日成交量")
        plt.plot(x, y_prev5, marker="s", label="前5日平均成交量")
        plt.title("涨停日前后成交量比较")
        plt.xlabel("涨停日期")
        plt.ylabel("成交量")

        # 刻度
        step = max(1, len(x) // 20)
        plt.xticks(x[::step], x_labels[::step], rotation=45)
        plt.legend()
        plt.tight_layout()
        out_path = os.path.join(self.output, "limit_up_volume_line.png")
        plt.savefig(out_path)
        plt.close()

#分析三画图----------------------------------------------------
    def plot_moving_average_signals(self, N):
        """画出收盘价与均线及金叉死叉信号的折线图。第一个参数是最近 N 天的数据。"""
        # 确保先有分析结果
        self.analyzer.analyze_average_cross()
        csv_path = os.path.join(self.output, "moving_average_signals.csv")
        df = pd.read_csv(csv_path, encoding="utf-8")

        # 只画最近 N 天的价格和均线
        
        df = df.tail(N).reset_index(drop=True)

        x = range(len(df))
        x_labels = df["日期"]
        y_close = df["收盘价"]
        y_ma_short = df["MA短期"]
        y_ma_long = df["MA长期"]

        plt.figure(figsize=(12, 6))
        plt.plot(x, y_close, label="收盘价", alpha=0.5)
        plt.plot(x, y_ma_short, label="短期均线 (MA5)", linestyle="--")
        plt.plot(x, y_ma_long, label="长期均线 (MA10)", linestyle="--")

        # 标记金叉和死叉
        for i, row in df.iterrows():
            if row["均线信号"] == "金叉":
                plt.plot(x[i], y_ma_short[i], marker="v", markersize=8, color="red")
            elif row["均线信号"] == "死叉":
                plt.plot(x[i], y_ma_short[i], marker="^", markersize=8, color="green")

        plt.title("收盘价与均线及金叉死叉信号（最近N天）")
        plt.xlabel("日期")
        plt.ylabel("价格（元）")

        # 稀疏日期刻度
        step = max(1, len(x) // 20)
        plt.xticks(x[::step], x_labels[::step], rotation=45)

        plt.legend()
        plt.tight_layout()
        out_path = os.path.join(self.output, "moving_average_signals.png")
        plt.savefig(out_path)
        plt.close()

#分析四画图----------------------------------------------------
    def plot_volatility_distribution(self):
        """根据波动等级画出日内振幅的分布柱状图。"""

        # 确保先有波动率分析结果
        self.analyzer.analyze_volatility()
        csv_path = os.path.join(self.output, "volatility_analysis.csv")
        df = pd.read_csv(csv_path, encoding="utf-8")
  # 统计不同波动等级对应的交易日数量
        order = ["低波动", "中等波动", "高波动"]
        counts = df["波动等级"].value_counts()
        counts = counts.reindex(order).fillna(0)

        x = list(counts.index)
        y = list(counts.values)

        plt.figure(figsize=(8, 5))
        plt.bar(x, y, color=["#8fd3f4", "#76b7b2", "#ff9da7"])
        plt.title("日内振幅波动等级分布")
        plt.xlabel("波动等级")
        plt.ylabel("交易日数量")
        plt.tight_layout()

        out_path = os.path.join(self.output, "volatility_distribution_bar.png")
        plt.savefig(out_path)
        plt.close()


def main():
    analyzer = Analyzer()
    plotter  = Draw(analyzer)
    plotter.plot_basic_stats_close()
    plotter.plot_limit_up_volume_lines(9.5,20)
    plotter.plot_moving_average_signals(200)
    plotter.plot_volatility_distribution()

if __name__ == "__main__":
    main()

