import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  Cell,
  ScatterChart,
  Scatter,
  LineChart,
  Line,
  PieChart,
  Pie
} from 'recharts';
import {
  TrendingUp,
  Users,
  DollarSign,
  Activity,
  FileText,
  MessageSquare,
  AlertTriangle,
  Search,
  Award,
  Download,
  RefreshCw,
  MapPin,
  Ticket,
  CheckCircle,
  HelpCircle,
  Send,
  Upload,
  User
} from 'lucide-react';

const API_BASE = 'http://localhost:8000';

function App() {
  const [activeTab, setActiveTab] = useState('executive');
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // CSV Upload States
  const [uploading, setUploading] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState(null);
  const [custFile, setCustFile] = useState(null);
  const [txFile, setTxFile] = useState(null);

  // Retrain states
  const [training, setTraining] = useState(false);
  const [trainingMetrics, setTrainingMetrics] = useState(null);

  // Recommendation Tab States
  const [searchId, setSearchId] = useState('CUST00001');
  const [searchedCustomer, setSearchedCustomer] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);

  // AI Consultant Tab States
  const [chatHistory, setChatHistory] = useState([
    {
      role: 'assistant',
      content: '### 🧠 Welcome to InsightForge AI Consultant!\n\nI am your dedicated executive analytics agent. I am directly connected to your active customer databases. Ask me complex business questions like:\n\n* *"Which customer segment generates the maximum profit?"*\n* *"What is our overall churn risk profile and support ticket correlation?"*\n* *"Give me a demographic income breakdown by location."*\n\nHow can I help you today?'
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const chatBottomRef = useRef(null);

  // Pagination for Churn Customers list
  const [churnSearch, setChurnSearch] = useState('');
  const [churnPage, setChurnPage] = useState(1);
  const [churnCustomers, setChurnCustomers] = useState([]);
  const [totalChurnCount, setTotalChurnCount] = useState(0);

  // Initial Data Fetch
  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE}/api/data/stats`);
      setStats(response.data);
      setError(null);
    } catch (err) {
      console.error(err);
      setError('Unable to load data. Please make sure the backend server is running and data is generated.');
    } finally {
      setLoading(false);
    }
  };

  // Fetch Churn Risk Customers
  useEffect(() => {
    if (activeTab === 'churn') {
      fetchChurnCustomers();
    }
  }, [activeTab, churnPage, churnSearch]);

  const fetchChurnCustomers = async () => {
    try {
      const offset = (churnPage - 1) * 12;
      const response = await axios.get(
        `${API_BASE}/api/data/processed?segment=At-Risk%20Customers&limit=12&offset=${offset}&search=${churnSearch}`
      );
      setChurnCustomers(response.data.data);
      setTotalChurnCount(response.data.total);
    } catch (err) {
      console.error('Failed to load churn customers list', err);
    }
  };

  // Handle CSV upload
  const handleUpload = async (e) => {
    e.preventDefault();
    if (!custFile && !txFile) {
      alert('Please select at least one CSV file to upload.');
      return;
    }
    setUploading(true);
    setUploadSuccess(null);
    const formData = new FormData();
    if (custFile) formData.append('customers', custFile);
    if (txFile) formData.append('transactions', txFile);

    try {
      const response = await axios.post(`${API_BASE}/api/data/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setUploadSuccess('Datasets uploaded and model pipeline completed successfully!');
      setTrainingMetrics(response.data.metrics);
      setCustFile(null);
      setTxFile(null);
      // Reset files in inputs
      document.getElementById('custFileInput').value = '';
      document.getElementById('txFileInput').value = '';
      // Refetch
      fetchStats();
    } catch (err) {
      console.error(err);
      alert('Upload failed. Verify files are valid customer/transaction formatted CSVs.');
    } finally {
      setUploading(false);
    }
  };

  // Handle manual model retraining
  const handleRetrain = async () => {
    setTraining(true);
    try {
      const response = await axios.post(`${API_BASE}/api/models/train`);
      setTrainingMetrics(response.data.metrics);
      alert('Models retrained and scored successfully on current databases!');
      fetchStats();
    } catch (err) {
      console.error(err);
      alert('Model retraining failed.');
    } finally {
      setTraining(false);
    }
  };

  // Handle Recommendations Lookup
  const handleSearchCustomer = async (idToSearch = null) => {
    const targetId = idToSearch || searchId;
    if (!targetId) return;
    setSearchLoading(true);
    setSearchError(null);
    setSearchedCustomer(null);
    try {
      const response = await axios.get(`${API_BASE}/api/models/predict/${targetId}`);
      setSearchedCustomer(response.data);
    } catch (err) {
      console.error(err);
      setSearchError('Customer ID not found in the databases.');
    } finally {
      setSearchLoading(false);
    }
  };

  // Handle chat submission
  const handleSendChat = async (presetText = null) => {
    const textToSend = presetText || chatInput;
    if (!textToSend.trim()) return;

    const userMsg = { role: 'user', content: textToSend };
    setChatHistory(prev => [...prev, userMsg]);
    setChatInput('');
    setChatLoading(true);

    try {
      const response = await axios.post(`${API_BASE}/api/consultant/chat`, {
        message: textToSend
      });
      setChatHistory(prev => [...prev, { role: 'assistant', content: response.data.response }]);
    } catch (err) {
      console.error(err);
      setChatHistory(prev => [
        ...prev,
        { role: 'assistant', content: '❌ Sorry, I encountered an error querying the database.' }
      ]);
    } finally {
      setChatLoading(false);
      // Auto-scroll chat
      setTimeout(() => {
        chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 100);
    }
  };

  // Helper to trigger view of a churned customer recommendations directly
  const handleViewCustomerRecs = (custID) => {
    setSearchId(custID);
    setActiveTab('recs');
    setTimeout(() => {
      handleSearchCustomer(custID);
    }, 150);
  };

  const COLORS = ['#6366f1', '#10b981', '#3b82f6', '#f43f5e', '#a855f7', '#fbbf24'];

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100 font-sans overflow-hidden">
      
      {/* Sidebar Navigation */}
      <aside className="w-72 bg-slate-900 border-r border-slate-800/80 flex flex-col justify-between shrink-0">
        <div>
          {/* Logo Brand Header */}
          <div className="p-6 bg-gradient-to-r from-violet-600/10 to-indigo-600/10 border-b border-slate-800/40">
            <div className="flex items-center gap-3">
              <div className="p-2.5 bg-gradient-to-tr from-violet-500 to-indigo-500 rounded-xl shadow-lg shadow-violet-500/20">
                <TrendingUp className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-lg font-black tracking-tight text-white">InsightForge AI</h1>
                <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-widest mt-0.5">Enterprise BI Hub</p>
              </div>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="p-4 space-y-1.5 mt-6">
            <button
              onClick={() => setActiveTab('executive')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'executive'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <DollarSign className="w-4 h-4" />
              Executive Overview
            </button>
            <button
              onClick={() => setActiveTab('segmentation')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'segmentation'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <Users className="w-4 h-4" />
              Customer Segments
            </button>
            <button
              onClick={() => setActiveTab('clv')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'clv'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <Award className="w-4 h-4" />
              Revenue & CLV Analytics
            </button>
            <button
              onClick={() => setActiveTab('churn')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'churn'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <AlertTriangle className="w-4 h-4" />
              Churn Risk Analytics
            </button>
            <button
              onClick={() => setActiveTab('recs')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'recs'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <User className="w-4 h-4" />
              Personalized Recs
            </button>
            <button
              onClick={() => setActiveTab('consultant')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-semibold tracking-wide transition-all ${
                activeTab === 'consultant'
                  ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white shadow-lg shadow-violet-500/10'
                  : 'text-slate-400 hover:bg-slate-800/40 hover:text-slate-200'
              }`}
            >
              <MessageSquare className="w-4 h-4" />
              AI Consultant Chat
            </button>
          </nav>
        </div>

        {/* Global Operations Panel (CSV / Retrain) */}
        <div className="p-4 border-t border-slate-800/60 bg-slate-950/40 space-y-4">
          <div className="text-xs font-bold text-slate-500 uppercase tracking-wider pl-1">Data Operations</div>
          
          {/* CSV File Upload Form */}
          <form onSubmit={handleUpload} className="space-y-2.5">
            <div className="space-y-1">
              <label className="text-[10px] text-slate-400 font-semibold flex items-center gap-1">
                <Upload className="w-3 h-3 text-violet-400" /> Customers CSV
              </label>
              <input
                id="custFileInput"
                type="file"
                accept=".csv"
                onChange={(e) => setCustFile(e.target.files[0])}
                className="w-full text-slate-350 text-[10px] bg-slate-850 p-1 rounded border border-slate-700/50 file:mr-2 file:py-0.5 file:px-1.5 file:rounded file:border-0 file:text-[10px] file:font-semibold file:bg-violet-600 file:text-white file:hover:bg-violet-700 file:cursor-pointer"
              />
            </div>
            <div className="space-y-1">
              <label className="text-[10px] text-slate-400 font-semibold flex items-center gap-1">
                <Upload className="w-3 h-3 text-indigo-400" /> Transactions CSV
              </label>
              <input
                id="txFileInput"
                type="file"
                accept=".csv"
                onChange={(e) => setTxFile(e.target.files[0])}
                className="w-full text-slate-350 text-[10px] bg-slate-850 p-1 rounded border border-slate-700/50 file:mr-2 file:py-0.5 file:px-1.5 file:rounded file:border-0 file:text-[10px] file:font-semibold file:bg-indigo-650 file:text-white file:hover:bg-indigo-700 file:cursor-pointer"
              />
            </div>
            <button
              type="submit"
              disabled={uploading || (!custFile && !txFile)}
              className="w-full py-1.5 bg-gradient-to-r from-violet-600 to-indigo-600 hover:from-violet-700 hover:to-indigo-700 disabled:from-slate-800 disabled:to-slate-800 disabled:cursor-not-allowed text-white text-[11px] font-bold rounded-lg transition-colors flex justify-center items-center gap-1.5"
            >
              {uploading ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Ingesting Data...
                </>
              ) : (
                <>Ingest New Datasets</>
              )}
            </button>
          </form>

          {/* Model Retraining trigger */}
          <button
            onClick={handleRetrain}
            disabled={training}
            className="w-full py-1.5 bg-slate-800 border border-slate-700/40 hover:bg-slate-750 disabled:bg-slate-900 disabled:cursor-not-allowed text-slate-200 text-[11px] font-bold rounded-lg transition-colors flex justify-center items-center gap-1.5"
          >
            {training ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Training Models...
              </>
            ) : (
              <>
                <RefreshCw className="w-3.5 h-3.5" /> Retrain ML Pipelines
              </>
            )}
          </button>

          {/* Download executive report */}
          <a
            href={`${API_BASE}/api/report/html`}
            download
            className="w-full py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold rounded-lg text-center block transition-colors flex justify-center items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Download HTML Report
          </a>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 bg-slate-950 flex flex-col overflow-hidden">
        
        {/* Top Navbar */}
        <header className="h-20 bg-slate-900 border-b border-slate-800/80 px-8 flex justify-between items-center shrink-0">
          <div className="flex items-center gap-3">
            <span className="px-2.5 py-0.5 bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 rounded-full text-xs font-semibold">Active Database</span>
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
            <span className="text-xs text-slate-400">Data Hub Connected</span>
          </div>

          <div className="flex items-center gap-4">
            <span className="text-xs text-slate-400">Current Scope: **2026-05-31**</span>
            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-violet-600 to-indigo-500 flex items-center justify-center font-extrabold text-white text-sm shadow-md">
              EX
            </div>
          </div>
        </header>

        {/* Dynamic Panel Content */}
        <div className="flex-1 overflow-y-auto p-8 relative">
          
          {loading && activeTab !== 'churn' && activeTab !== 'recs' && activeTab !== 'consultant' && (
            <div className="absolute inset-0 bg-slate-950/80 backdrop-blur flex flex-col justify-center items-center z-50">
              <RefreshCw className="w-12 h-12 text-violet-500 animate-spin mb-4" />
              <p className="text-sm font-semibold text-slate-400">Analyzing models and compiling dashboard stats...</p>
            </div>
          )}

          {error && (
            <div className="p-6 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-xl mb-8 flex items-center gap-3">
              <AlertTriangle className="w-5 h-5 shrink-0" />
              <div>
                <p className="font-bold">System Status Warning</p>
                <p className="text-xs mt-1">{error}</p>
              </div>
            </div>
          )}

          {uploadSuccess && (
            <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 rounded-xl mb-8 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-4 h-4" />
                <span className="text-xs font-semibold">{uploadSuccess}</span>
              </div>
              <button onClick={() => setUploadSuccess(null)} className="text-xs text-emerald-500 hover:text-emerald-400 font-bold">Dismiss</button>
            </div>
          )}

          {/* TAB 1: EXECUTIVE OVERVIEW */}
          {activeTab === 'executive' && stats && (
            <div className="space-y-8 animate-fadeIn">
              
              {/* KPI Cards Grid */}
              <div className="grid grid-cols-4 gap-6">
                
                <div className="relative overflow-hidden bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl hover:-translate-y-1 transition-all duration-300 group">
                  <div className="absolute top-0 right-0 w-24 h-24 bg-violet-600/10 rounded-full blur-xl group-hover:scale-125 transition-transform"></div>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-semibold text-slate-450 uppercase tracking-wider">Gross Revenues</p>
                      <h3 className="text-3xl font-black text-white mt-2">${stats.kpis.totalRevenue.toLocaleString()}</h3>
                    </div>
                    <div className="p-3 bg-violet-500/10 border border-violet-500/20 rounded-xl">
                      <DollarSign className="w-5 h-5 text-violet-400" />
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-4 flex items-center gap-1">
                    <span className="text-emerald-400 font-semibold flex items-center gap-0.5">Average Basket:</span> ${stats.kpis.averageOrderValue}
                  </p>
                </div>

                <div className="relative overflow-hidden bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl hover:-translate-y-1 transition-all duration-300 group">
                  <div className="absolute top-0 right-0 w-24 h-24 bg-indigo-600/10 rounded-full blur-xl group-hover:scale-125 transition-transform"></div>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-semibold text-slate-450 uppercase tracking-wider">Active Customers</p>
                      <h3 className="text-3xl font-black text-white mt-2">{stats.kpis.totalCustomers.toLocaleString()}</h3>
                    </div>
                    <div className="p-3 bg-indigo-500/10 border border-indigo-500/20 rounded-xl">
                      <Users className="w-5 h-5 text-indigo-400" />
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-4 flex items-center gap-1">
                    <span className="text-indigo-400 font-semibold">Total Orders:</span> {stats.kpis.totalTransactions.toLocaleString()}
                  </p>
                </div>

                <div className="relative overflow-hidden bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl hover:-translate-y-1 transition-all duration-300 group">
                  <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-600/10 rounded-full blur-xl group-hover:scale-125 transition-transform"></div>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-semibold text-slate-450 uppercase tracking-wider">Average Income</p>
                      <h3 className="text-3xl font-black text-white mt-2">${stats.kpis.averageIncome.toLocaleString(undefined, {maximumFractionDigits: 0})}</h3>
                    </div>
                    <div className="p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
                      <TrendingUp className="w-5 h-5 text-emerald-400" />
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-4 flex items-center gap-1">
                    <span className="text-emerald-450 font-semibold">Average Age:</span> {stats.kpis.averageAge} yrs
                  </p>
                </div>

                <div className="relative overflow-hidden bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl hover:-translate-y-1 transition-all duration-300 group">
                  <div className="absolute top-0 right-0 w-24 h-24 bg-rose-600/10 rounded-full blur-xl group-hover:scale-125 transition-transform"></div>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-semibold text-slate-450 uppercase tracking-wider">Customer Churn Rate</p>
                      <h3 className="text-3xl font-black text-white mt-2">{(stats.kpis.churnRate * 100).toFixed(2)}%</h3>
                    </div>
                    <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl">
                      <Activity className="w-5 h-5 text-rose-400" />
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-4 flex items-center gap-1">
                    <span className="text-rose-400 font-semibold">Target Mitigation:</span> active retention rules
                  </p>
                </div>

              </div>

              {/* Main Charts Grid */}
              <div className="grid grid-cols-3 gap-6">
                
                {/* Monthly Trend Area Chart */}
                <div className="col-span-2 bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Monthly Revenue & Sales Volume</h4>
                  <div className="h-[320px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={stats.monthlyTrend}>
                        <defs>
                          <linearGradient id="colorRev" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4}/>
                            <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="YearMonth" stroke="#64748b" fontSize={10} />
                        <YAxis stroke="#64748b" fontSize={10} />
                        <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155' }} />
                        <Legend />
                        <Area type="monotone" dataKey="Revenue" stroke="#6366f1" strokeWidth={2} fillOpacity={1} fill="url(#colorRev)" name="Revenues ($)" />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Product category breakdown Bar Chart */}
                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Product Categories Share</h4>
                  <div className="h-[320px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={stats.productCategories} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis type="number" stroke="#64748b" fontSize={10} />
                        <YAxis dataKey="ProductCategory" type="category" stroke="#64748b" fontSize={10} width={80} />
                        <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155' }} />
                        <Bar dataKey="Revenue" fill="#4f46e5" radius={[0, 4, 4, 0]}>
                          {stats.productCategories.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

              </div>

              {/* Geographic Revenue Table */}
              <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-violet-400" /> Geographic Performance Analysis
                </h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400 uppercase tracking-wider font-bold">
                        <th className="py-3 px-4">Location</th>
                        <th className="py-3 px-4 text-center">Customer Count</th>
                        <th className="py-3 px-4 text-right">Total Revenue</th>
                        <th className="py-3 px-4 text-center">Avg Churn Risk</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/40">
                      {stats.locations.map((loc, idx) => (
                        <tr key={idx} className="hover:bg-slate-850/40 transition-colors">
                          <td className="py-3.5 px-4 font-semibold text-white">{loc.Location}</td>
                          <td className="py-3.5 px-4 text-center text-slate-300">{loc.Count}</td>
                          <td className="py-3.5 px-4 text-right text-indigo-400 font-bold">${loc.TotalRevenue.toLocaleString(undefined, {maximumFractionDigits:2})}</td>
                          <td className="py-3.5 px-4 text-center">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              loc.ChurnRate > 0.4 ? 'bg-rose-500/10 text-rose-450' : 'bg-emerald-500/10 text-emerald-400'
                            }`}>
                              {(loc.ChurnRate * 100).toFixed(1)}%
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

            </div>
          )}

          {/* TAB 2: CUSTOMER SEGMENTATION */}
          {activeTab === 'segmentation' && stats && (
            <div className="space-y-8 animate-fadeIn">
              
              {/* Segments summary distribution cards */}
              <div className="grid grid-cols-4 gap-6">
                {stats.segments.map((seg, idx) => (
                  <div key={idx} className="bg-slate-900 border border-slate-800/80 rounded-2xl p-5 shadow-lg relative">
                    <div className="w-1.5 h-12 rounded absolute top-5 left-0" style={{backgroundColor: COLORS[idx % COLORS.length]}}></div>
                    <h5 className="font-extrabold text-white text-sm pl-2">{seg.Segment}</h5>
                    <div className="mt-4 flex justify-between items-end pl-2">
                      <div>
                        <p className="text-[10px] text-slate-450 uppercase">Customers</p>
                        <p className="text-xl font-bold text-slate-100 mt-1">{seg.Count}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-[10px] text-slate-450 uppercase">Segment Spend</p>
                        <p className="text-sm font-semibold text-indigo-400 mt-1">${seg.TotalRevenue.toLocaleString(undefined, {maximumFractionDigits:0})}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Scatter Plot + Breakdown Grid */}
              <div className="grid grid-cols-3 gap-6">
                
                {/* Visualizing Segment clusters in scatter chart */}
                <div className="col-span-2 bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Demographic Cluster Scatterplot (Monetary vs Size)</h4>
                  <div className="h-[340px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis type="number" dataKey="Count" name="Segment Size (Customers)" stroke="#64748b" label={{ value: 'Customers (Size)', position: 'insideBottom', offset: -5, fill: '#64748b', fontSize: 10 }} />
                        <YAxis type="number" dataKey="TotalRevenue" name="Revenue ($)" stroke="#64748b" label={{ value: 'Total Revenue ($)', angle: -90, position: 'insideLeft', offset: 0, fill: '#64748b', fontSize: 10 }} />
                        <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                        {stats.segments.map((seg, idx) => (
                          <Scatter
                            key={idx}
                            name={seg.Segment}
                            data={[seg]}
                            fill={COLORS[idx % COLORS.length]}
                          />
                        ))}
                        <Legend />
                      </ScatterChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Pie Chart of customer share */}
                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
                  <h4 className="text-sm font-bold text-white mb-4 uppercase tracking-wider">Cohort Share Distribution</h4>
                  <div className="h-[250px] relative">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={stats.segments}
                          dataKey="Count"
                          nameKey="Segment"
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={90}
                          paddingAngle={3}
                        >
                          {stats.segments.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[10px]">
                    {stats.segments.map((seg, idx) => (
                      <div key={idx} className="flex items-center gap-1.5">
                        <span className="w-2.5 h-2.5 rounded-sm shrink-0" style={{backgroundColor: COLORS[idx % COLORS.length]}}></span>
                        <span className="text-slate-400 truncate">{seg.Segment}</span>
                      </div>
                    ))}
                  </div>
                </div>

              </div>

              {/* Detailed metrics table */}
              <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Advanced Cohort Financial Matrix</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400 uppercase tracking-wider font-bold">
                        <th className="py-3 px-4">Customer Cohort</th>
                        <th className="py-3 px-4 text-center">Cohort Volume</th>
                        <th className="py-3 px-4 text-right">Revenue Generated</th>
                        <th className="py-3 px-4 text-center">Avg Churn probability</th>
                        <th className="py-3 px-4 text-right">Avg Customer Lifetime Value (CLV)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/40">
                      {stats.segments.map((seg, idx) => (
                        <tr key={idx} className="hover:bg-slate-850/40 transition-colors">
                          <td className="py-4 px-4 font-bold text-white flex items-center gap-2">
                            <span className="w-2.5 h-2.5 rounded-full" style={{backgroundColor: COLORS[idx % COLORS.length]}}></span>
                            {seg.Segment}
                          </td>
                          <td className="py-4 px-4 text-center text-slate-300">{seg.Count}</td>
                          <td className="py-4 px-4 text-right text-indigo-400 font-bold">${seg.TotalRevenue.toLocaleString(undefined, {maximumFractionDigits: 2})}</td>
                          <td className="py-4 px-4 text-center">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              seg.ChurnRate > 0.4 ? 'bg-rose-500/10 text-rose-455' : 'bg-emerald-500/10 text-emerald-400'
                            }`}>
                              {(seg.ChurnRate * 100).toFixed(1)}%
                            </span>
                          </td>
                          <td className="py-4 px-4 text-right text-emerald-450 font-bold">${seg.AvgCLV.toLocaleString(undefined, {maximumFractionDigits: 2})}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

            </div>
          )}

          {/* TAB 3: REVENUE & CLV ANALYTICS */}
          {activeTab === 'clv' && stats && (
            <div className="space-y-8 animate-fadeIn">
              
              {/* Double Bar Chart comparing income and CLV */}
              <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Cohort Financial Potential: Avg Income vs Avg Customer Value (CLV)</h4>
                <div className="h-[360px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={stats.segments}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="Segment" stroke="#64748b" fontSize={10} />
                      <YAxis stroke="#64748b" fontSize={10} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155' }} />
                      <Legend />
                      <Bar dataKey="AvgCLV" fill="#10b981" name="Avg Projected CLV ($)" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* CLV Distribution Curve and Insights */}
              <div className="grid grid-cols-3 gap-6">
                
                <div className="col-span-2 bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h4 className="text-sm font-bold text-white mb-6 uppercase tracking-wider">Projected CLV Slope Across Cohorts</h4>
                  <div className="h-[280px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={stats.segments}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="Segment" stroke="#64748b" fontSize={10} />
                        <YAxis stroke="#64748b" fontSize={10} />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="AvgCLV" stroke="#a855f7" strokeWidth={3} activeDot={{ r: 8 }} name="Lifetime Value Target ($)" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl flex flex-col justify-center">
                  <h5 className="font-extrabold text-white mb-3">Model Prediction Insights</h5>
                  <p className="text-xs text-slate-400 leading-relaxed space-y-2">
                    Our machine learning models predict **CLV** by mapping customer transaction histories, coupon discount usage, support touchpoints, and digital engagement.
                    <br /><br />
                    - **Top Driver**: Purchase monetary frequency. High transaction volume combined with steady engagement yields maximum projected CLV.
                    <br /><br />
                    - **Secondary Driver**: Support tickets. High rates of support tickets act as a decay factor, reducing projected lifetime retention spans by up to **35%**.
                  </p>
                </div>

              </div>

            </div>
          )}

          {/* TAB 4: CHURN RISK ANALYTICS */}
          {activeTab === 'churn' && (
            <div className="space-y-8 animate-fadeIn">
              
              {/* Churn Risk KPIs and stats */}
              <div className="grid grid-cols-3 gap-6">
                
                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h5 className="text-xs font-bold text-rose-400 uppercase tracking-wider mb-2">Primary Churn Driver</h5>
                  <div className="flex items-center gap-3 mt-4">
                    <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl">
                      <Ticket className="w-6 h-6 text-rose-455" />
                    </div>
                    <div>
                      <p className="text-lg font-black text-white">Support Tickets</p>
                      <p className="text-xs text-slate-400">Strong positive correlation (+0.48)</p>
                    </div>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h5 className="text-xs font-bold text-indigo-400 uppercase tracking-wider mb-2">Retention Anchor</h5>
                  <div className="flex items-center gap-3 mt-4">
                    <div className="p-3 bg-indigo-500/10 border border-indigo-500/20 rounded-xl">
                      <Activity className="w-6 h-6 text-indigo-400" />
                    </div>
                    <div>
                      <p className="text-lg font-black text-white">Engagement Score</p>
                      <p className="text-xs text-slate-400">Strong negative correlation (-0.52)</p>
                    </div>
                  </div>
                </div>

                <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                  <h5 className="text-xs font-bold text-violet-400 uppercase tracking-wider mb-2">High Risk Cohort size</h5>
                  <div className="flex items-center gap-3 mt-4">
                    <div className="p-3 bg-violet-500/10 border border-violet-500/20 rounded-xl">
                      <Users className="w-6 h-6 text-violet-400" />
                    </div>
                    <div>
                      <p className="text-lg font-black text-white">{totalChurnCount} Customers</p>
                      <p className="text-xs text-slate-400">Requires immediate win-back campaigns</p>
                    </div>
                  </div>
                </div>

              </div>

              {/* Filter and Paginated churners list */}
              <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
                  <div>
                    <h4 className="text-sm font-bold text-white uppercase tracking-wider">Actionable Churn Win-Back Targets</h4>
                    <p className="text-[11px] text-slate-450 mt-1">Listing customers with high support tickets and declining engagement</p>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <div className="relative">
                      <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        placeholder="Search ID or Location..."
                        value={churnSearch}
                        onChange={(e) => { setChurnSearch(e.target.value); setChurnPage(1); }}
                        className="bg-slate-950 border border-slate-800 text-xs text-slate-200 pl-9 pr-4 py-2 rounded-xl focus:outline-none focus:border-violet-600 w-56"
                      />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  {churnCustomers.map((cust, idx) => (
                    <div key={idx} className="bg-slate-850/40 border border-slate-800 rounded-xl p-5 hover:border-slate-700/80 transition-colors">
                      <div className="flex justify-between items-start">
                        <div>
                          <p className="font-mono text-xs font-black text-rose-400">{cust.CustomerID}</p>
                          <p className="text-[10px] text-slate-400 mt-1">{cust.Age} yrs • {cust.Gender} • {cust.Location}</p>
                        </div>
                        <span className="px-2 py-0.5 bg-rose-500/10 text-rose-455 text-[10px] font-bold rounded">
                          At Risk
                        </span>
                      </div>
                      
                      <div className="grid grid-cols-2 gap-4 mt-4 py-2 border-y border-slate-800/60 text-[10px]">
                        <div>
                          <p className="text-slate-450">Support Tickets</p>
                          <p className="text-xs font-bold text-white mt-0.5 flex items-center gap-1">
                            <Ticket className="w-3.5 h-3.5 text-rose-400" /> {cust.SupportTickets}
                          </p>
                        </div>
                        <div>
                          <p className="text-slate-450">Engagement</p>
                          <p className="text-xs font-bold text-white mt-0.5">{cust.EngagementScore}/10</p>
                        </div>
                      </div>

                      <div className="flex justify-between items-center mt-4">
                        <p className="text-xs font-bold text-slate-100">${cust.Monetary.toLocaleString()}</p>
                        <button
                          onClick={() => handleViewCustomerRecs(cust.CustomerID)}
                          className="px-3 py-1 bg-violet-600 hover:bg-violet-700 active:scale-95 transition-all text-white text-[10px] font-bold rounded-lg"
                        >
                          View Recs
                        </button>
                      </div>
                    </div>
                  ))}
                  {churnCustomers.length === 0 && (
                    <div className="col-span-3 text-center py-8 text-xs text-slate-450">No customers found matching search criteria.</div>
                  )}
                </div>

                {/* Pagination Controls */}
                {totalChurnCount > 12 && (
                  <div className="flex justify-center items-center gap-4 mt-8 pt-4 border-t border-slate-800/40">
                    <button
                      onClick={() => setChurnPage(p => Math.max(1, p - 1))}
                      disabled={churnPage === 1}
                      className="px-3 py-1 bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-750 text-xs font-bold rounded-lg text-slate-300"
                    >
                      Prev
                    </button>
                    <span className="text-xs text-slate-400 font-semibold">Page {churnPage} of {Math.ceil(totalChurnCount / 12)}</span>
                    <button
                      onClick={() => setChurnPage(p => (p * 12 < totalChurnCount ? p + 1 : p))}
                      disabled={churnPage * 12 >= totalChurnCount}
                      className="px-3 py-1 bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed hover:bg-slate-750 text-xs font-bold rounded-lg text-slate-300"
                    >
                      Next
                    </button>
                  </div>
                )}

              </div>

            </div>
          )}

          {/* TAB 5: PERSONALIZED RECOMMENDATIONS */}
          {activeTab === 'recs' && (
            <div className="space-y-8 animate-fadeIn">
              
              {/* Search Bar lookup */}
              <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl max-w-xl mx-auto text-center">
                <h4 className="text-sm font-bold text-white uppercase tracking-wider mb-2">Customer Predictive Scoring & Win-Back Lookup</h4>
                <p className="text-[11px] text-slate-400 mb-6">Enter a valid Customer ID (e.g. CUST00001 to CUST01000) to retrieve predictive churn gauges and tailored marketing actions.</p>
                <div className="flex items-center gap-3">
                  <div className="relative flex-1">
                    <User className="w-4 h-4 text-slate-500 absolute left-4 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      placeholder="Enter Customer ID (CUST00001)..."
                      value={searchId}
                      onChange={(e) => setSearchId(e.target.value.toUpperCase())}
                      className="bg-slate-950 border border-slate-800 text-sm text-slate-200 pl-11 pr-4 py-3 rounded-xl focus:outline-none focus:border-violet-650 w-full"
                    />
                  </div>
                  <button
                    onClick={() => handleSearchCustomer()}
                    disabled={searchLoading || !searchId}
                    className="px-6 py-3 bg-gradient-to-r from-violet-650 to-indigo-650 hover:from-violet-700 hover:to-indigo-700 disabled:from-slate-800 disabled:to-slate-800 text-xs font-bold rounded-xl text-white transition-all flex items-center gap-2"
                  >
                    {searchLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                    Scoring Engine
                  </button>
                </div>
                {searchError && <p className="text-xs text-rose-455 font-semibold mt-3 text-left pl-2">{searchError}</p>}
              </div>

              {/* Searched Results Panels */}
              {searchedCustomer && (
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 animate-fadeIn">
                  
                  {/* Left: Demographics and Behaviors */}
                  <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl space-y-6">
                    <div>
                      <span className="px-2 py-0.5 bg-indigo-500/10 text-indigo-400 rounded text-[10px] font-bold uppercase">{searchedCustomer.Predictions.Segment}</span>
                      <h4 className="text-xl font-black text-white mt-2 font-mono">{searchedCustomer.CustomerID}</h4>
                      <p className="text-xs text-slate-400 mt-1">Signed up since {searchedCustomer.Demographics.SignUpDate}</p>
                    </div>

                    <div className="space-y-4 pt-4 border-t border-slate-800/60 text-xs">
                      <h5 className="font-extrabold text-slate-300 uppercase tracking-wider text-[10px]">Demographic Profile</h5>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <p className="text-slate-450 text-[10px]">Age / Gender</p>
                          <p className="font-semibold text-white mt-0.5">{searchedCustomer.Demographics.Age} yrs / {searchedCustomer.Demographics.Gender}</p>
                        </div>
                        <div>
                          <p className="text-slate-450 text-[10px]">Location</p>
                          <p className="font-semibold text-white mt-0.5 flex items-center gap-1">
                            <MapPin className="w-3.5 h-3.5 text-violet-400" /> {searchedCustomer.Demographics.Location}
                          </p>
                        </div>
                        <div className="col-span-2">
                          <p className="text-slate-455 text-[10px]">Household Annual Income</p>
                          <p className="font-semibold text-emerald-400 mt-0.5">${searchedCustomer.Demographics.Income.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-4 pt-4 border-t border-slate-800/60 text-xs">
                      <h5 className="font-extrabold text-slate-300 uppercase tracking-wider text-[10px]">Customer Purchase Behaviors</h5>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <p className="text-slate-450 text-[10px]">Total Order Volume</p>
                          <p className="font-semibold text-white mt-0.5">{searchedCustomer.Behavior.Frequency} Transactions</p>
                        </div>
                        <div>
                          <p className="text-slate-450 text-[10px]">Gross Basket Revenue</p>
                          <p className="font-semibold text-indigo-400 mt-0.5">${searchedCustomer.Behavior.Monetary.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-slate-455 text-[10px]">Recency Span</p>
                          <p className="font-semibold text-white mt-0.5">{searchedCustomer.Behavior.Recency} Days</p>
                        </div>
                        <div>
                          <p className="text-slate-450 text-[10px]">Favorite Category</p>
                          <p className="font-semibold text-white mt-0.5">{searchedCustomer.Behavior.FavoriteCategory}</p>
                        </div>
                      </div>
                    </div>

                  </div>

                  {/* Middle: Predictions Dial Gauges */}
                  <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
                    <div>
                      <h4 className="text-sm font-bold text-white uppercase tracking-wider mb-6">AI ML Predictive Models Scopes</h4>
                      
                      {/* Churn Risk semi-circle dial */}
                      <div className="text-center py-6 border-b border-slate-800/60">
                        <p className="text-xs text-slate-450 uppercase">Churn Probability Risk</p>
                        <div className="relative w-40 h-20 mx-auto overflow-hidden mt-4">
                          <div className="absolute inset-0 rounded-t-full border-[10px] border-slate-850"></div>
                          <div
                            className="absolute inset-0 rounded-t-full border-[10px] origin-bottom transition-transform duration-1000"
                            style={{
                              transform: `rotate(${(searchedCustomer.Predictions.ChurnRisk * 180)}deg)`,
                              borderColor: searchedCustomer.Predictions.ChurnRisk > 0.6 ? '#f43f5e' : searchedCustomer.Predictions.ChurnRisk > 0.3 ? '#fbbf24' : '#10b981'
                            }}
                          ></div>
                          <div className="absolute bottom-0 inset-x-0 text-center">
                            <span className="text-2xl font-black text-white">{(searchedCustomer.Predictions.ChurnRisk * 100).toFixed(0)}%</span>
                          </div>
                        </div>
                        <p className={`text-xs font-extrabold mt-3 ${
                          searchedCustomer.Predictions.ChurnRisk > 0.6 ? 'text-rose-455' : searchedCustomer.Predictions.ChurnRisk > 0.3 ? 'text-yellow-500' : 'text-emerald-400'
                        }`}>
                          {searchedCustomer.Predictions.ChurnRisk > 0.6 ? 'EXTREME ALERT RISK' : searchedCustomer.Predictions.ChurnRisk > 0.3 ? 'MODERATE RETENTION ALERT' : 'STABLE ACTIVE COHORT'}
                        </p>
                      </div>

                      {/* CLV potential indicator */}
                      <div className="grid grid-cols-2 gap-4 py-6 text-center">
                        <div>
                          <p className="text-[10px] text-slate-450 uppercase">Predicted Lifetime Value (CLV)</p>
                          <p className="text-2xl font-black text-emerald-400 mt-2">${searchedCustomer.Predictions.PredictedCLV.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-[10px] text-slate-455 uppercase">Predicted Revenue Potential</p>
                          <p className="text-2xl font-black text-indigo-400 mt-2">${searchedCustomer.Predictions.RevenuePotential.toLocaleString()}</p>
                        </div>
                      </div>

                    </div>

                    <div className="p-4 bg-slate-950/40 border border-slate-800 rounded-xl text-[10px] leading-relaxed text-slate-400">
                      <strong>Score Note:</strong> CLV represents historical value optimized against projected activity slopes and penalized by high churn risks. Focus win-backs to preserve CLV.
                    </div>
                  </div>

                  {/* Right: Top 5 actionable recommendations */}
                  <div className="bg-slate-900 border border-slate-800/80 rounded-2xl p-6 shadow-xl flex flex-col">
                    <h4 className="text-sm font-bold text-white uppercase tracking-wider mb-6 flex items-center gap-2">
                      <Award className="w-4 h-4 text-emerald-400 animate-pulse" /> Top 5 AI Win-Back Actions
                    </h4>
                    
                    <div className="space-y-4 flex-1">
                      {searchedCustomer.Recommendations.map((rec, idx) => (
                        <div key={idx} className="flex gap-3 items-start p-3 bg-slate-850/30 border border-slate-800 rounded-xl">
                          <div className="w-5 h-5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center justify-center text-[10px] font-bold shrink-0 mt-0.5">
                            {idx + 1}
                          </div>
                          <p className="text-xs text-slate-300 leading-relaxed">{rec}</p>
                        </div>
                      ))}
                    </div>
                  </div>

                </div>
              )}

            </div>
          )}

          {/* TAB 6: AI BUSINESS CONSULTANT CHAT */}
          {activeTab === 'consultant' && (
            <div className="h-[calc(100vh-140px)] flex gap-6 animate-fadeIn">
              
              {/* Left Panel: recommended templates lookup */}
              <div className="w-80 bg-slate-900 border border-slate-800/80 rounded-2xl p-5 flex flex-col shrink-0 overflow-y-auto">
                <h5 className="font-extrabold text-white text-xs uppercase tracking-wider mb-4">Recommended Queries</h5>
                <div className="space-y-3">
                  <button
                    onClick={() => handleSendChat("Which customer segment generates maximum profit?")}
                    className="w-full text-left p-3.5 bg-slate-850/40 border border-slate-800 hover:border-violet-600 rounded-xl transition-all group"
                  >
                    <p className="text-xs text-white font-semibold group-hover:text-violet-400 transition-colors">Segment Financials</p>
                    <p className="text-[10px] text-slate-450 mt-1">"Which customer segment generates maximum profit?"</p>
                  </button>
                  <button
                    onClick={() => handleSendChat("What is the average customer income by location?")}
                    className="w-full text-left p-3.5 bg-slate-850/40 border border-slate-800 hover:border-violet-600 rounded-xl transition-all group"
                  >
                    <p className="text-xs text-white font-semibold group-hover:text-violet-400 transition-colors">Geographic Income</p>
                    <p className="text-[10px] text-slate-455 mt-1">"What is the average customer income by location?"</p>
                  </button>
                  <button
                    onClick={() => handleSendChat("Which product categories are most popular and profitable?")}
                    className="w-full text-left p-3.5 bg-slate-850/40 border border-slate-800 hover:border-violet-600 rounded-xl transition-all group"
                  >
                    <p className="text-xs text-white font-semibold group-hover:text-violet-400 transition-colors">Product Demand Share</p>
                    <p className="text-[10px] text-slate-450 mt-1">"Which product categories are most popular?"</p>
                  </button>
                  <button
                    onClick={() => handleSendChat("What are the key drivers behind customer churn risk?")}
                    className="w-full text-left p-3.5 bg-slate-850/40 border border-slate-800 hover:border-violet-600 rounded-xl transition-all group"
                  >
                    <p className="text-xs text-white font-semibold group-hover:text-violet-400 transition-colors">Churn Risk Drivers</p>
                    <p className="text-[10px] text-slate-450 mt-1">"What is our overall churn risk profile?"</p>
                  </button>
                </div>
              </div>

              {/* Right Panel: Chat dialogue window */}
              <div className="flex-1 bg-slate-900 border border-slate-800/80 rounded-2xl flex flex-col overflow-hidden relative">
                
                {/* Chat Feed */}
                <div className="flex-1 overflow-y-auto p-6 space-y-6">
                  {chatHistory.map((msg, idx) => (
                    <div
                      key={idx}
                      className={`flex gap-3 items-start ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      {msg.role === 'assistant' && (
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-violet-600 to-indigo-500 flex items-center justify-center font-black text-xs text-white shrink-0 mt-1 shadow-md">
                          AI
                        </div>
                      )}
                      <div className={`p-4 rounded-2xl max-w-2xl text-xs leading-relaxed space-y-3 shadow-md ${
                        msg.role === 'user'
                          ? 'bg-gradient-to-r from-violet-600 to-indigo-650 text-white rounded-tr-none'
                          : 'bg-slate-850 text-slate-200 rounded-tl-none border border-slate-800'
                      }`}>
                        
                        {/* Markdown / Plain Text custom renderer */}
                        <div className="whitespace-pre-wrap font-sans">
                          {msg.content.split('\n').map((line, lIdx) => {
                            if (line.startsWith('###')) {
                              return <h3 key={lIdx} className="text-sm font-black text-white mt-4 mb-2 first:mt-0">{line.replace('###', '').trim()}</h3>;
                            }
                            if (line.startsWith('*') || line.startsWith('-')) {
                              return <li key={lIdx} className="ml-4 list-disc mt-1">{line.substring(1).trim()}</li>;
                            }
                            if (line.startsWith('|')) {
                              // basic table format mapping
                              return <div key={lIdx} className="font-mono text-[10px] bg-slate-950/60 p-1.5 rounded border border-slate-800 my-1">{line}</div>;
                            }
                            return <p key={lIdx} className="mt-1 first:mt-0">{line}</p>;
                          })}
                        </div>
                      </div>
                    </div>
                  ))}
                  {chatLoading && (
                    <div className="flex gap-3 items-start justify-start">
                      <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-violet-600 to-indigo-500 flex items-center justify-center font-black text-xs text-white shrink-0 mt-1 shadow-md animate-pulse">
                        AI
                      </div>
                      <div className="bg-slate-850 text-slate-400 p-4 rounded-2xl rounded-tl-none border border-slate-800 flex items-center gap-2 text-xs">
                        <RefreshCw className="w-3.5 h-3.5 animate-spin text-violet-400" />
                        AI Business Consultant is calculating metrics...
                      </div>
                    </div>
                  )}
                  <div ref={chatBottomRef}></div>
                </div>

                {/* Chat Input form */}
                <form
                  onSubmit={(e) => { e.preventDefault(); handleSendChat(); }}
                  className="p-4 bg-slate-950/40 border-t border-slate-800/60 flex items-center gap-3"
                >
                  <input
                    type="text"
                    placeholder="Ask the AI Consultant about customer churn rates, popular product categories, locations..."
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    className="flex-1 bg-slate-950 border border-slate-800 rounded-xl text-xs text-slate-200 px-4 py-3.5 focus:outline-none focus:border-violet-650"
                  />
                  <button
                    type="submit"
                    disabled={chatLoading || !chatInput.trim()}
                    className="p-3 bg-gradient-to-r from-violet-650 to-indigo-650 hover:from-violet-750 hover:to-indigo-750 disabled:from-slate-800 disabled:to-slate-800 text-white rounded-xl shadow-lg shadow-violet-500/10 transition-colors shrink-0"
                  >
                    <Send className="w-4 h-4" />
                  </button>
                </form>

              </div>

            </div>
          )}

        </div>
      </main>

    </div>
  );
}

export default App;
