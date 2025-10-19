import React, { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import {
  Calendar,
  TrendingUp,
  BarChart3,
  Grid,
  Search,
  Plus,
  X,
  Clock,
  Info,
} from "lucide-react";

const apiService = {
  async getAvailableAssets() {
    const response = await fetch("http://localhost:5000/api/assets");
    return await response.json();
  },

  async getAvailableIntervals() {
    const response = await fetch("http://localhost:5000/api/intervals");
    return await response.json();
  },

  async getFinancialData(symbols, startDate, endDate, interval = "1mo") {
    const response = await fetch("http://localhost:5000/api/data", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        symbols,
        start_date: startDate,
        end_date: endDate,
        interval,
      }),
    });
    return await response.json();
  },

  async searchSymbols(query) {
    const response = await fetch(
      `http://localhost:5000/api/search?q=${encodeURIComponent(query)}`
    );
    return await response.json();
  },
};

// Mock API service - replace with actual backend calls
const mockApiService = {
  async getAvailableAssets() {
    return {
      success: true,
      assets: [
        "S&P 500",
        "NASDAQ",
        "BTC",
        "ETH",
        "XRP",
        "SOL",
        "Gold",
        "Oil",
        "AAPL",
        "GOOGL",
        "TSLA",
      ],
    };
  },

  async getFinancialData(symbols, startDate, endDate) {
    // Mock data generation for demonstration
    const generateMockData = (symbol, basePrice = 100, volatility = 0.1) => {
      const data = [];
      const dates = [];
      let currentPrice = basePrice;

      const start = new Date(startDate);
      const end = new Date(endDate);
      const months = Math.ceil((end - start) / (1000 * 60 * 60 * 24 * 30));

      for (let i = 0; i < months; i++) {
        const date = new Date(start);
        date.setMonth(start.getMonth() + i);
        dates.push(date.toISOString().split("T")[0]);

        const change = (Math.random() - 0.5) * 2 * volatility;
        currentPrice *= 1 + change;
        data.push(Math.round(currentPrice * 100) / 100);
      }

      const returns = data.map((price, i) =>
        i === 0 ? 0 : (price - data[i - 1]) / data[i - 1]
      );

      const cumulativeReturns = returns.reduce((acc, ret, i) => {
        const cumRet = i === 0 ? 0 : acc[i - 1] + ret;
        acc.push(cumRet);
        return acc;
      }, []);

      return {
        dates,
        prices: data,
        returns,
        cumulative_returns: cumulativeReturns,
      };
    };

    const mockData = {};
    const volatilities = {
      "S&P 500": 0.05,
      NASDAQ: 0.07,
      BTC: 0.15,
      ETH: 0.18,
      XRP: 0.25,
      SOL: 0.3,
      Gold: 0.03,
      Oil: 0.12,
    };

    symbols.forEach((symbol) => {
      const vol = volatilities[symbol] || 0.1;
      const basePrice = symbol.includes("BTC")
        ? 45000
        : symbol.includes("ETH")
        ? 3000
        : symbol.includes("S&P")
        ? 4500
        : 100;
      mockData[symbol] = generateMockData(symbol, basePrice, vol);
    });

    // Calculate correlation matrix
    const correlation = {};
    symbols.forEach((s1) => {
      correlation[s1] = {};
      symbols.forEach((s2) => {
        if (s1 === s2) {
          correlation[s1][s2] = 1.0;
        } else {
          correlation[s1][s2] =
            Math.round((Math.random() * 1.6 - 0.8) * 100) / 100;
        }
      });
    });

    // Calculate statistics
    const statistics = {};
    symbols.forEach((symbol) => {
      const returns = mockData[symbol].returns.slice(1);
      const prices = mockData[symbol].prices;
      statistics[symbol] = {
        mean_return:
          Math.round(
            (returns.reduce((a, b) => a + b, 0) / returns.length) * 10000
          ) / 100,
        volatility:
          Math.round(
            Math.sqrt(returns.reduce((a, r) => a + r * r, 0) / returns.length) *
              10000
          ) / 100,
        total_return:
          Math.round(
            mockData[symbol].cumulative_returns[
              mockData[symbol].cumulative_returns.length - 1
            ] * 10000
          ) / 100,
        current_price: prices[prices.length - 1],
        max_price: Math.max(...prices),
        min_price: Math.min(...prices),
      };
    });

    return {
      success: true,
      data: mockData,
      correlation,
      statistics,
    };
  },
};

const FinancialDashboard = () => {
  const [selectedAssets, setSelectedAssets] = useState([
    "S&P 500",
    "BTC",
    "ETH",
  ]);
  const [dateRange, setDateRange] = useState({
    start: "2023-01-01",
    end: "2024-12-31",
  });
  const [selectedInterval, setSelectedInterval] = useState("1mo");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("prices");
  const [availableAssets, setAvailableAssets] = useState([]);
  const [availableIntervals, setAvailableIntervals] = useState({});
  const [searchTerm, setSearchTerm] = useState("");
  const [showAddAsset, setShowAddAsset] = useState(false);

  useEffect(() => {
    loadAvailableAssets();
    loadAvailableIntervals();
    loadData();
  }, []);

  const loadAvailableAssets = async () => {
    try {
      const response = await apiService.getAvailableAssets();
      setAvailableAssets(response.assets);
    } catch (error) {
      console.error("Failed to load available assets:", error);
    }
  };

  const loadAvailableIntervals = async () => {
    try {
      const response = await apiService.getAvailableIntervals();
      setAvailableIntervals(response);
    } catch (error) {
      console.error("Failed to load available intervals:", error);
    }
  };

  const loadData = async () => {
    if (selectedAssets.length === 0) return;

    setLoading(true);
    try {
      const response = await apiService.getFinancialData(
        selectedAssets,
        dateRange.start,
        dateRange.end,
        selectedInterval
      );
      setData(response);
    } catch (error) {
      console.error("Failed to load data:", error);
    } finally {
      setLoading(false);
    }
  };

  const prepareChartData = () => {
    if (!data?.data) return [];

    const firstAsset = selectedAssets[0];
    const dates = data.data[firstAsset]?.dates || [];

    return dates.map((date, index) => {
      const point = {
        date: formatDateForChart(date, selectedInterval),
      };

      selectedAssets.forEach((asset) => {
        const assetData = data.data[asset];
        if (assetData) {
          if (activeTab === "prices") {
            point[asset] = assetData.prices[index];
          } else if (activeTab === "returns") {
            point[asset] = assetData.returns[index] * 100;
          } else if (activeTab === "cumulative") {
            point[asset] = assetData.cumulative_returns[index] * 100;
          }
        }
      });

      return point;
    });
  };

  const formatDateForChart = (dateString, interval) => {
    const date = new Date(dateString);

    // For intraday intervals, show time
    if (["1m", "2m", "5m", "15m", "30m", "1h"].includes(interval)) {
      return date.toLocaleString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    }

    // For daily and longer intervals, show date only
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: interval === "1y" ? "numeric" : undefined,
    });
  };

  const getYAxisLabel = () => {
    switch (activeTab) {
      case "prices":
        return "Price ($)";
      case "returns":
        return `${getReturnPeriodLabel()} Return (%)`;
      case "cumulative":
        return "Cumulative Return (%)";
      default:
        return "Value";
    }
  };

  const getReturnPeriodLabel = () => {
    const intervalLabels = {
      "1m": "Minute",
      "2m": "2-Minute",
      "5m": "5-Minute",
      "15m": "15-Minute",
      "30m": "30-Minute",
      "1h": "Hourly",
      "1d": "Daily",
      "1wk": "Weekly",
      "1mo": "Monthly",
      "3mo": "Quarterly",
      "1y": "Annual",
    };
    return intervalLabels[selectedInterval] || "Period";
  };

  const addAsset = (asset) => {
    if (!selectedAssets.includes(asset)) {
      setSelectedAssets([...selectedAssets, asset]);
      setShowAddAsset(false);
      setSearchTerm("");
    }
  };

  const removeAsset = (asset) => {
    setSelectedAssets(selectedAssets.filter((a) => a !== asset));
  };

  const filteredAssets = availableAssets.filter(
    (asset) =>
      asset.toLowerCase().includes(searchTerm.toLowerCase()) &&
      !selectedAssets.includes(asset)
  );

  const getIntervalsByCategory = () => {
    if (!availableIntervals.categories) return {};

    const categorizedIntervals = {};
    Object.entries(availableIntervals.categories).forEach(
      ([category, intervals]) => {
        categorizedIntervals[category] = intervals.map((interval) => ({
          value: interval,
          ...availableIntervals.intervals[interval],
        }));
      }
    );
    return categorizedIntervals;
  };

  const getIntervalWarning = () => {
    if (!selectedInterval || !availableIntervals.intervals) return null;

    const intervalInfo = availableIntervals.intervals[selectedInterval];
    if (!intervalInfo) return null;

    if (["1m", "2m", "5m", "15m", "30m"].includes(selectedInterval)) {
      return "⚠️ Intraday data is limited to ~7 days by Yahoo Finance";
    }

    if (selectedInterval === "1h") {
      return "ℹ️ Hourly data is limited to ~2 years by Yahoo Finance";
    }

    return null;
  };

  const colors = [
    "#3B82F6",
    "#EF4444",
    "#10B981",
    "#F59E0B",
    "#8B5CF6",
    "#F97316",
    "#06B6D4",
    "#84CC16",
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="text-4xl font-bold text-white mb-4">
            Financial Market Comparison Dashboard
          </h1>
          <p className="text-slate-300">
            Compare traditional markets with cryptocurrencies across different
            time intervals
          </p>
        </div>

        {/* Controls */}
        <div className="bg-white/10 backdrop-blur-md rounded-xl p-6 mb-8">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Date Range */}
            <div>
              <label className="block text-white mb-2 flex items-center">
                <Calendar className="w-4 h-4 mr-2" />
                Date Range
              </label>
              <div className="grid grid-cols-1 gap-2">
                <input
                  type="date"
                  value={dateRange.start}
                  onChange={(e) =>
                    setDateRange({ ...dateRange, start: e.target.value })
                  }
                  className="bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white placeholder-white/50"
                />
                <input
                  type="date"
                  value={dateRange.end}
                  onChange={(e) =>
                    setDateRange({ ...dateRange, end: e.target.value })
                  }
                  className="bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white placeholder-white/50"
                />
              </div>
            </div>

            {/* Interval Selection */}
            <div>
              <label className="block text-white mb-2 flex items-center">
                <Clock className="w-4 h-4 mr-2" />
                Time Interval
              </label>
              <select
                value={selectedInterval}
                onChange={(e) => setSelectedInterval(e.target.value)}
                className="w-full bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white"
              >
                {Object.entries(getIntervalsByCategory()).map(
                  ([category, intervals]) => (
                    <optgroup key={category} label={category}>
                      {intervals.map((interval) => (
                        <option
                          key={interval.value}
                          value={interval.value}
                          className="bg-slate-800"
                        >
                          {interval.name} - {interval.description}
                        </option>
                      ))}
                    </optgroup>
                  )
                )}
              </select>
              {getIntervalWarning() && (
                <div className="mt-1 text-xs text-yellow-400 flex items-start">
                  <Info className="w-3 h-3 mr-1 mt-0.5 flex-shrink-0" />
                  <span>{getIntervalWarning()}</span>
                </div>
              )}
            </div>

            {/* Selected Assets */}
            <div>
              <label className="block text-white mb-2">Selected Assets</label>
              <div className="flex flex-wrap gap-2 mb-2">
                {selectedAssets.map((asset, index) => (
                  <span
                    key={asset}
                    className="bg-blue-500/20 text-white px-3 py-1 rounded-full text-sm flex items-center"
                    style={{
                      backgroundColor: `${colors[index % colors.length]}20`,
                    }}
                  >
                    {asset}
                    <button
                      onClick={() => removeAsset(asset)}
                      className="ml-2 hover:bg-white/20 rounded-full p-0.5"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>
              {showAddAsset ? (
                <div className="relative">
                  <input
                    type="text"
                    placeholder="Search assets..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white placeholder-white/50"
                  />
                  {filteredAssets.length > 0 && (
                    <div className="absolute top-full left-0 right-0 bg-slate-800 border border-white/30 rounded-lg mt-1 max-h-40 overflow-y-auto z-10">
                      {filteredAssets.map((asset) => (
                        <button
                          key={asset}
                          onClick={() => addAsset(asset)}
                          className="w-full text-left px-3 py-2 text-white hover:bg-white/20"
                        >
                          {asset}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <button
                  onClick={() => setShowAddAsset(true)}
                  className="flex items-center text-blue-400 hover:text-blue-300"
                >
                  <Plus className="w-4 h-4 mr-1" />
                  Add Asset
                </button>
              )}
            </div>

            {/* Load Data Button */}
            <div className="flex items-end">
              <button
                onClick={loadData}
                disabled={loading}
                className="w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-semibold transition-all duration-200"
              >
                {loading ? "Loading..." : "Load Data"}
              </button>
            </div>
          </div>

          {/* Current Settings Display */}
          <div className="mt-4 pt-4 border-t border-white/20">
            <div className="flex flex-wrap gap-4 text-sm text-slate-300">
              <span>
                <strong>Period:</strong> {dateRange.start} to {dateRange.end}
              </span>
              <span>
                <strong>Interval:</strong>{" "}
                {availableIntervals.intervals?.[selectedInterval]?.name ||
                  selectedInterval}
              </span>
              <span>
                <strong>Assets:</strong> {selectedAssets.length}
              </span>
              {data && (
                <span>
                  <strong>Data Points:</strong>{" "}
                  {data.metadata?.total_data_points || 0}
                </span>
              )}
            </div>
          </div>
        </div>

        {data && (
          <>
            {/* Chart Tabs */}
            <div className="bg-white/10 backdrop-blur-md rounded-xl mb-6">
              <div className="flex border-b border-white/20">
                {[
                  { key: "prices", label: "Prices", icon: TrendingUp },
                  {
                    key: "returns",
                    label: `${getReturnPeriodLabel()} Returns`,
                    icon: BarChart3,
                  },
                  {
                    key: "cumulative",
                    label: "Cumulative Returns",
                    icon: TrendingUp,
                  },
                ].map((tab) => {
                  const Icon = tab.icon;
                  return (
                    <button
                      key={tab.key}
                      onClick={() => setActiveTab(tab.key)}
                      className={`flex items-center px-6 py-4 font-medium transition-colors ${
                        activeTab === tab.key
                          ? "text-blue-400 border-b-2 border-blue-400"
                          : "text-slate-300 hover:text-white"
                      }`}
                    >
                      <Icon className="w-4 h-4 mr-2" />
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              {/* Chart */}
              <div className="p-6">
                <ResponsiveContainer width="100%" height={400}>
                  <LineChart data={prepareChartData()}>
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="rgba(255,255,255,0.1)"
                    />
                    <XAxis
                      dataKey="date"
                      stroke="rgba(255,255,255,0.7)"
                      tick={{ fontSize: 12 }}
                      interval={Math.max(
                        1,
                        Math.floor(prepareChartData().length / 20)
                      )}
                    />
                    <YAxis
                      stroke="rgba(255,255,255,0.7)"
                      tick={{ fontSize: 12 }}
                      label={{
                        value: getYAxisLabel(),
                        angle: -90,
                        position: "insideLeft",
                        style: {
                          textAnchor: "middle",
                          fill: "rgba(255,255,255,0.7)",
                        },
                      }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "rgba(0,0,0,0.8)",
                        border: "1px solid rgba(255,255,255,0.2)",
                        borderRadius: "8px",
                        color: "white",
                      }}
                      labelStyle={{ color: "rgba(255,255,255,0.9)" }}
                    />
                    <Legend />
                    {selectedAssets.map((asset, index) => (
                      <Line
                        key={asset}
                        type="monotone"
                        dataKey={asset}
                        stroke={colors[index % colors.length]}
                        strokeWidth={2}
                        dot={false}
                        activeDot={{ r: 4 }}
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Statistics and Correlation */}
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
              {/* Statistics */}
              <div className="bg-white/10 backdrop-blur-md rounded-xl p-6">
                <h3 className="text-xl font-semibold text-white mb-4 flex items-center">
                  <BarChart3 className="w-5 h-5 mr-2" />
                  Asset Statistics (
                  {availableIntervals.intervals?.[selectedInterval]?.name})
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-white/20">
                        <th className="text-left py-2 text-slate-300">Asset</th>
                        <th className="text-right py-2 text-slate-300">
                          Current Price
                        </th>
                        <th className="text-right py-2 text-slate-300">
                          Total Return (%)
                        </th>
                        <th className="text-right py-2 text-slate-300">
                          Volatility (%)
                        </th>
                        <th className="text-right py-2 text-slate-300">
                          Data Points
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedAssets.map((asset, index) => {
                        const stats = data.statistics[asset];
                        return (
                          <tr key={asset} className="border-b border-white/10">
                            <td className="py-3">
                              <span
                                className="inline-block w-3 h-3 rounded-full mr-2"
                                style={{
                                  backgroundColor:
                                    colors[index % colors.length],
                                }}
                              ></span>
                              <span className="text-white font-medium">
                                {asset}
                              </span>
                              {stats?.data_source === "mock_data" && (
                                <span
                                  className="ml-2 text-xs text-yellow-400"
                                  title="Using mock data"
                                >
                                  (Mock)
                                </span>
                              )}
                            </td>
                            <td className="text-right py-3 text-white">
                              ${stats?.current_price.toLocaleString()}
                            </td>
                            <td
                              className={`text-right py-3 ${
                                stats?.total_return >= 0
                                  ? "text-green-400"
                                  : "text-red-400"
                              }`}
                            >
                              {stats?.total_return.toFixed(2)}%
                            </td>
                            <td className="text-right py-3 text-slate-300">
                              {stats?.volatility.toFixed(2)}%
                            </td>
                            <td className="text-right py-3 text-slate-300">
                              {stats?.data_points}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Correlation Matrix */}
              <div className="bg-white/10 backdrop-blur-md rounded-xl p-6">
                <h3 className="text-xl font-semibold text-white mb-4 flex items-center">
                  <Grid className="w-5 h-5 mr-2" />
                  Correlation Matrix
                </h3>
                <div
                  className="grid gap-2"
                  style={{
                    gridTemplateColumns: `repeat(${
                      selectedAssets.length + 1
                    }, 1fr)`,
                  }}
                >
                  {/* Header row */}
                  <div></div>
                  {selectedAssets.map((asset) => (
                    <div
                      key={asset}
                      className="text-xs text-slate-300 text-center font-medium"
                    >
                      {asset.length > 8 ? asset.substring(0, 8) + "..." : asset}
                    </div>
                  ))}

                  {/* Data rows */}
                  {selectedAssets.map((asset1) => (
                    <React.Fragment key={asset1}>
                      <div className="text-xs text-slate-300 font-medium">
                        {asset1.length > 8
                          ? asset1.substring(0, 8) + "..."
                          : asset1}
                      </div>
                      {selectedAssets.map((asset2) => {
                        const corr = data.correlation[asset1]?.[asset2] || 0;
                        const intensity = Math.abs(corr);
                        const color =
                          corr > 0
                            ? `rgba(34, 197, 94, ${intensity})`
                            : `rgba(239, 68, 68, ${intensity})`;
                        return (
                          <div
                            key={`${asset1}-${asset2}`}
                            className="text-xs text-white text-center py-1 rounded"
                            style={{ backgroundColor: color }}
                            title={`${asset1} vs ${asset2}: ${corr.toFixed(3)}`}
                          >
                            {corr.toFixed(2)}
                          </div>
                        );
                      })}
                    </React.Fragment>
                  ))}
                </div>
                <p className="text-xs text-slate-400 mt-2">
                  Green: Positive correlation, Red: Negative correlation
                </p>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default FinancialDashboard;
