import json
import time
from typing import Dict, List, Optional
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

from config import Config
from utils.logger import setup_logger

# 配置日志
logger = setup_logger("AnalyzeAgent", log_level=Config.LOG_LEVEL)

class AnalyzeAgent:
    """分析/策略智能体"""
    
    def __init__(self):
        """初始化分析智能体"""
        self.strategies = {
            "double_ma": self._double_ma_strategy,
            "macd": self._macd_strategy,
            "grid": self._grid_strategy,
            "momentum": self._momentum_strategy,
            "turtle": self._turtle_strategy,
            "bollinger": self._bollinger_strategy,
            "rsi": self._rsi_strategy,
            "ml": self._ml_strategy,
            "ml_advanced": self._ml_advanced_strategy,
            "mean_reversion": self._mean_reversion_strategy,
            "breakout": self._breakout_strategy,
            "volume_weighted": self._volume_weighted_strategy
        }
        
        # 机器学习模型
        self.ml_model = None
        self.ml_advanced_model = None
        self._init_ml_model()
        self._init_ml_advanced_model()
    
    def run_backtest(self, strategy_name: str, data: pd.DataFrame, params: Dict) -> Dict:
        """运行策略回测"""
        if strategy_name not in self.strategies:
            return {"error": f"策略 {strategy_name} 不存在"}
        
        try:
            # 运行策略
            signals = self.strategies[strategy_name](data, params)
            
            # 计算绩效指标
            performance = self._calculate_performance(data, signals)
            
            return {
                "strategy": strategy_name,
                "params": params,
                "performance": performance,
                "signals": signals.tolist()
            }
        except Exception as e:
            logger.error(f"回测失败: {e}")
            return {"error": str(e)}
    
    def generate_signal(self, strategy_name: str, data: pd.DataFrame, params: Dict) -> Dict:
        """生成实盘信号"""
        if strategy_name not in self.strategies:
            return {"error": f"策略 {strategy_name} 不存在"}
        
        try:
            # 运行策略
            signals = self.strategies[strategy_name](data, params)
            
            # 获取最新信号
            latest_signal = signals.iloc[-1] if not signals.empty else 0
            
            return {
                "strategy": strategy_name,
                "params": params,
                "latest_signal": int(latest_signal),
                "signal_time": time.time()
            }
        except Exception as e:
            logger.error(f"生成信号失败: {e}")
            return {"error": str(e)}
    
    def _double_ma_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """双均线策略"""
        fast_period = params.get("fast_period", 10)
        slow_period = params.get("slow_period", 20)
        
        # 计算移动平均线
        data['fast_ma'] = data['close'].rolling(window=fast_period).mean()
        data['slow_ma'] = data['close'].rolling(window=slow_period).mean()
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['fast_ma'] > data['slow_ma']] = 1
        signals[data['fast_ma'] < data['slow_ma']] = -1
        
        return signals
    
    def _macd_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """MACD策略"""
        fast_period = params.get("fast_period", 12)
        slow_period = params.get("slow_period", 26)
        signal_period = params.get("signal_period", 9)
        
        # 计算MACD
        data['ema_fast'] = data['close'].ewm(span=fast_period, adjust=False).mean()
        data['ema_slow'] = data['close'].ewm(span=slow_period, adjust=False).mean()
        data['macd'] = data['ema_fast'] - data['ema_slow']
        data['signal'] = data['macd'].ewm(span=signal_period, adjust=False).mean()
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['macd'] > data['signal']] = 1
        signals[data['macd'] < data['signal']] = -1
        
        return signals
    
    def _grid_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """网格策略"""
        grid_spacing = params.get("grid_spacing", 0.05)
        base_price = params.get("base_price", data['close'].iloc[0])
        
        # 计算网格
        signals = pd.Series(0, index=data.index)
        
        for i in range(1, len(data)):
            price = data['close'].iloc[i]
            price_diff = price - base_price
            grid_level = int(price_diff / (base_price * grid_spacing))
            
            if grid_level > 0:
                signals.iloc[i] = -1  # 卖出
            elif grid_level < 0:
                signals.iloc[i] = 1  # 买入
        
        return signals
    
    def _momentum_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """动量策略"""
        lookback_period = params.get("lookback_period", 10)
        
        # 计算动量
        data['momentum'] = data['close'].pct_change(periods=lookback_period)
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['momentum'] > 0] = 1
        signals[data['momentum'] < 0] = -1
        
        return signals
    
    def _turtle_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """海龟交易策略"""
        entry_period = params.get("entry_period", 20)
        exit_period = params.get("exit_period", 10)
        
        # 计算高点和低点
        data['high'] = data['close'].rolling(window=entry_period).max()
        data['low'] = data['close'].rolling(window=entry_period).min()
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['close'] > data['high'].shift(1)] = 1  # 突破买入
        signals[data['close'] < data['low'].shift(1)] = -1  # 突破卖出
        
        return signals
    
    def _bollinger_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """布林带策略"""
        period = params.get("period", 20)
        std_dev = params.get("std_dev", 2)
        
        # 计算布林带
        data['ma'] = data['close'].rolling(window=period).mean()
        data['std'] = data['close'].rolling(window=period).std()
        data['upper'] = data['ma'] + data['std'] * std_dev
        data['lower'] = data['ma'] - data['std'] * std_dev
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['close'] > data['upper']] = -1  # 突破上轨卖出
        signals[data['close'] < data['lower']] = 1  # 突破下轨买入
        
        return signals
    
    def _rsi_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """RSI策略"""
        period = params.get("period", 14)
        overbought = params.get("overbought", 70)
        oversold = params.get("oversold", 30)
        
        # 计算RSI
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        data['rsi'] = 100 - (100 / (1 + rs))
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['rsi'] > overbought] = -1  # 超买卖出
        signals[data['rsi'] < oversold] = 1  # 超卖买入
        
        return signals
    
    def _init_ml_model(self):
        """初始化机器学习模型"""
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.preprocessing import StandardScaler
            self.ml_model = LogisticRegression()
            self.scaler = StandardScaler()
            logger.info("机器学习模型初始化成功")
        except Exception as e:
            logger.error(f"初始化机器学习模型失败: {e}")
            self.ml_model = None
    
    def _init_ml_advanced_model(self):
        """初始化高级机器学习模型"""
        try:
            from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
            from sklearn.preprocessing import StandardScaler
            self.ml_advanced_model = {
                "rf": RandomForestClassifier(n_estimators=100, random_state=42),
                "gb": GradientBoostingClassifier(n_estimators=100, random_state=42)
            }
            self.scaler_advanced = StandardScaler()
            logger.info("高级机器学习模型初始化成功")
        except Exception as e:
            logger.error(f"初始化高级机器学习模型失败: {e}")
            self.ml_advanced_model = None
    
    def _ml_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """机器学习策略"""
        if not self.ml_model:
            # 如果没有机器学习模型，返回默认信号
            return pd.Series(0, index=data.index)
        
        try:
            # 准备特征
            data['return'] = data['close'].pct_change()
            data['ma5'] = data['close'].rolling(window=5).mean()
            data['ma20'] = data['close'].rolling(window=20).mean()
            data['volatility'] = data['return'].rolling(window=20).std()
            
            # 生成标签
            data['label'] = np.where(data['return'].shift(-1) > 0, 1, -1)
            
            # 去除NaN值
            features = ['ma5', 'ma20', 'volatility']
            X = data[features].dropna()
            y = data['label'].loc[X.index]  # 确保标签与特征长度一致
            
            if len(X) < 10:
                return pd.Series(0, index=data.index)
            
            # 训练模型
            X_scaled = self.scaler.fit_transform(X)
            self.ml_model.fit(X_scaled, y)
            
            # 预测
            X_test = self.scaler.transform(data[features].fillna(0))
            predictions = self.ml_model.predict(X_test)
            
            return pd.Series(predictions, index=data.index)
        except Exception as e:
            logger.error(f"机器学习策略失败: {e}")
            return pd.Series(0, index=data.index)
    
    def _ml_advanced_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """高级机器学习策略"""
        if not self.ml_advanced_model:
            # 如果没有高级机器学习模型，返回默认信号
            return pd.Series(0, index=data.index)
        
        try:
            # 准备特征
            data['return'] = data['close'].pct_change()
            data['ma5'] = data['close'].rolling(window=5).mean()
            data['ma20'] = data['close'].rolling(window=20).mean()
            data['ma60'] = data['close'].rolling(window=60).mean()
            data['volatility'] = data['return'].rolling(window=20).std()
            data['momentum'] = data['return'].rolling(window=10).sum()
            data['rsi'] = self._calculate_rsi(data['close'], 14)
            
            # 生成标签
            data['label'] = np.where(data['return'].shift(-1) > 0, 1, -1)
            
            # 去除NaN值
            features = ['ma5', 'ma20', 'ma60', 'volatility', 'momentum', 'rsi']
            X = data[features].dropna()
            y = data['label'].loc[X.index]  # 确保标签与特征长度一致
            
            if len(X) < 20:
                return pd.Series(0, index=data.index)
            
            # 选择模型
            model_name = params.get('model', 'rf')
            model = self.ml_advanced_model.get(model_name, self.ml_advanced_model['rf'])
            
            # 训练模型
            X_scaled = self.scaler_advanced.fit_transform(X)
            model.fit(X_scaled, y)
            
            # 预测
            X_test = self.scaler_advanced.transform(data[features].fillna(0))
            predictions = model.predict(X_test)
            
            return pd.Series(predictions, index=data.index)
        except Exception as e:
            logger.error(f"高级机器学习策略失败: {e}")
            return pd.Series(0, index=data.index)
    
    def _mean_reversion_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """均值回归策略"""
        lookback_period = params.get("lookback_period", 20)
        threshold = params.get("threshold", 2)
        
        # 计算均值和标准差
        data['mean'] = data['close'].rolling(window=lookback_period).mean()
        data['std'] = data['close'].rolling(window=lookback_period).std()
        data['z_score'] = (data['close'] - data['mean']) / data['std']
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['z_score'] > threshold] = -1  # 偏离均值过多，卖出
        signals[data['z_score'] < -threshold] = 1  # 偏离均值过少，买入
        
        return signals
    
    def _breakout_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """突破策略"""
        breakout_period = params.get("breakout_period", 20)
        
        # 计算突破水平
        data['high'] = data['close'].rolling(window=breakout_period).max()
        data['low'] = data['close'].rolling(window=breakout_period).min()
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['close'] > data['high'].shift(1)] = 1  # 突破新高，买入
        signals[data['close'] < data['low'].shift(1)] = -1  # 突破新低，卖出
        
        return signals
    
    def _volume_weighted_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
        """成交量加权策略"""
        lookback_period = params.get("lookback_period", 20)
        
        # 计算成交量加权价格
        if 'volume' not in data.columns:
            # 如果没有成交量数据，使用默认信号
            return pd.Series(0, index=data.index)
        
        data['vwap'] = (data['close'] * data['volume']).rolling(window=lookback_period).sum() / data['volume'].rolling(window=lookback_period).sum()
        
        # 生成信号
        signals = pd.Series(0, index=data.index)
        signals[data['close'] > data['vwap']] = 1  # 价格高于成交量加权平均，买入
        signals[data['close'] < data['vwap']] = -1  # 价格低于成交量加权平均，卖出
        
        return signals
    
    def _calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_performance(self, data: pd.DataFrame, signals: pd.Series) -> Dict:
        """计算绩效指标"""
        # 计算每日收益率
        data['return'] = data['close'].pct_change()
        
        # 计算策略收益率
        data['strategy_return'] = signals.shift(1) * data['return']
        
        # 计算累计收益率
        data['cumulative_return'] = (1 + data['strategy_return']).cumprod()
        
        # 计算最大回撤
        data['cumulative_max'] = data['cumulative_return'].cummax()
        data['drawdown'] = (data['cumulative_return'] - data['cumulative_max']) / data['cumulative_max']
        max_drawdown = data['drawdown'].min()
        
        # 计算年化收益率
        total_return = data['cumulative_return'].iloc[-1] - 1
        days = len(data)
        annual_return = (1 + total_return) ** (252 / days) - 1
        
        # 计算夏普比率（假设无风险利率为0）
        sharpe_ratio = np.sqrt(252) * data['strategy_return'].mean() / data['strategy_return'].std() if data['strategy_return'].std() != 0 else 0
        
        return {
            "total_return": total_return,
            "annual_return": annual_return,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "trades": int(abs(signals.diff()).sum() / 2),
            "days": days
        }
    
    def optimize_strategy(self, strategy_name: str, data: pd.DataFrame, param_ranges: Dict) -> Dict:
        """优化策略参数"""
        best_params = None
        best_performance = None
        best_sharpe = -float('inf')
        
        # 遍历参数组合
        for param_name, param_range in param_ranges.items():
            for param_value in param_range:
                params = {param_name: param_value}
                result = self.run_backtest(strategy_name, data, params)
                
                if "performance" in result:
                    sharpe = result["performance"]["sharpe_ratio"]
                    if sharpe > best_sharpe:
                        best_sharpe = sharpe
                        best_params = params
                        best_performance = result["performance"]
        
        return {
            "strategy": strategy_name,
            "best_params": best_params,
            "best_performance": best_performance,
            "best_sharpe": best_sharpe
        }
    
    def create_test_data(self, days: int = 100) -> pd.DataFrame:
        """创建测试数据"""
        dates = pd.date_range(start=datetime.now() - timedelta(days=days), periods=days)
        price = 100.0
        prices = []
        
        for i in range(days):
            price += np.random.normal(0, 1)
            prices.append(price)
        
        data = pd.DataFrame({
            "date": dates,
            "close": prices
        })
        data.set_index("date", inplace=True)
        
        return data

# 测试代码
if __name__ == "__main__":
    agent = AnalyzeAgent()
    
    # 创建测试数据
    data = agent.create_test_data(100)
    
    # 测试双均线策略
    print("测试双均线策略:")
    result = agent.run_backtest("double_ma", data, {"fast_period": 10, "slow_period": 20})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试MACD策略
    print("\n测试MACD策略:")
    result = agent.run_backtest("macd", data, {"fast_period": 12, "slow_period": 26, "signal_period": 9})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试网格策略
    print("\n测试网格策略:")
    result = agent.run_backtest("grid", data, {"grid_spacing": 0.05, "base_price": data['close'].iloc[0]})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试动量策略
    print("\n测试动量策略:")
    result = agent.run_backtest("momentum", data, {"lookback_period": 10})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试海龟交易策略
    print("\n测试海龟交易策略:")
    result = agent.run_backtest("turtle", data, {"entry_period": 20, "exit_period": 10})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试布林带策略
    print("\n测试布林带策略:")
    result = agent.run_backtest("bollinger", data, {"period": 20, "std_dev": 2})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试RSI策略
    print("\n测试RSI策略:")
    result = agent.run_backtest("rsi", data, {"period": 14, "overbought": 70, "oversold": 30})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试机器学习策略
    print("\n测试机器学习策略:")
    result = agent.run_backtest("ml", data, {})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试高级机器学习策略
    print("\n测试高级机器学习策略:")
    result = agent.run_backtest("ml_advanced", data, {"model": "rf"})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试均值回归策略
    print("\n测试均值回归策略:")
    result = agent.run_backtest("mean_reversion", data, {"lookback_period": 20, "threshold": 2})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试突破策略
    print("\n测试突破策略:")
    result = agent.run_backtest("breakout", data, {"breakout_period": 20})
    print(json.dumps(result["performance"], indent=2))
    
    # 测试成交量加权策略
    print("\n测试成交量加权策略:")
    # 添加成交量数据
    data['volume'] = np.random.randint(1000, 10000, size=len(data))
    result = agent.run_backtest("volume_weighted", data, {"lookback_period": 20})
    print(json.dumps(result["performance"], indent=2))
    
    # 生成实盘信号
    print("\n生成实盘信号:")
    signal = agent.generate_signal("ml_advanced", data, {"model": "gb"})
    print(json.dumps(signal, indent=2))