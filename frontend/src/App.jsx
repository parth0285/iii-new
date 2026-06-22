import React, { useState, useEffect } from 'react';
import { 
  Search, Upload, FileText, Database, Award, 
  FileSpreadsheet, Plus, X, Loader2, BookOpen, 
  GraduationCap, Calendar, Compass, Globe, 
  CheckCircle, FileDown, User, Mail, Phone, MapPin, 
  Linkedin, Github, ShieldAlert
} from 'lucide-react';

const API_BASE = 'http://localhost:8000';

export default function App() {
  const [candidates, setCandidates] = useState([]);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterQual, setFilterQual] = useState('all');
  const [batchReport, setBatchReport] = useState(null);
  const [backendStatus, setBackendStatus] = useState('checking');

  // Check health on load and fetch list
  useEffect(() => {
    fetchCandidates();
    checkHealth();
  }, []);

  const checkHealth = async () => {
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (res.ok) setBackendStatus('connected');
      else setBackendStatus('disconnected');
    } catch {
      setBackendStatus('disconnected');
    }
  };

  const fetchCandidates = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/candidates`);
      if (res.ok) {
        const data = await res.json();
        setCandidates(data);
      }
    } catch (err) {
      console.error('Error fetching candidates:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData
      });
      if (res.ok) {
        const newCandidate = await res.json();
        setCandidates(prev => [newCandidate, ...prev]);
        setSelectedCandidate(newCandidate);
        alert('Resume uploaded and parsed successfully!');
      } else {
        const error = await res.json();
        alert(`Parsing Failed: ${error.detail || 'Unknown error'}`);
      }
    } catch (err) {
      console.error(err);
      alert('Error uploading and parsing file.');
    } finally {
      setUploading(false);
    }
  };

  const runBatchParse = async () => {
    setLoading(true);
    setBatchReport(null);
    try {
      const res = await fetch(`${API_BASE}/parse-all`, { method: 'POST' });
      if (res.ok) {
        const report = await res.json();
        setBatchReport(report);
        fetchCandidates();
        alert('Batch processing completed!');
      } else {
        alert('Batch parsing failed.');
      }
    } catch (err) {
      console.error(err);
      alert('Error running batch parse.');
    } finally {
      setLoading(false);
    }
  };

  const viewCandidateDetails = async (id) => {
    try {
      const res = await fetch(`${API_BASE}/candidate/${id}`);
      if (res.ok) {
        const fullData = await res.json();
        setSelectedCandidate(fullData);
      }
    } catch (err) {
      console.error('Error fetching candidate details:', err);
    }
  };

  // Filter & Search Candidates
  const filteredCandidates = candidates.filter(c => {
    const matchesSearch = c.candidate_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      c.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (c.location && c.location.toLowerCase().includes(searchTerm.toLowerCase()));
    
    if (filterQual === 'all') return matchesSearch;
    if (filterQual === 'phd') return matchesSearch && c.phd;
    if (filterQual === 'post_graduate') return matchesSearch && c.post_graduate && !c.phd;
    if (filterQual === 'graduate') return matchesSearch && c.graduate && !c.post_graduate && !c.phd;
    return matchesSearch;
  });

  // Calculate Aggregates
  const totalCount = candidates.length;
  const phdCount = candidates.filter(c => c.phd).length;
  const avgConfidence = totalCount > 0 
    ? (candidates.reduce((sum, c) => sum + c.confidence_score, 0) / totalCount * 100).toFixed(0)
    : 0;
  const avgTeachingExp = totalCount > 0
    ? (candidates.reduce((sum, c) => sum + c.teaching_experience_years, 0) / totalCount).toFixed(1)
    : 0.0;

  return (
    <div className="min-h-screen bg-[#0B0F19] text-slate-100 flex flex-col antialiased">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-[#111827]/80 backdrop-blur sticky top-0 z-40 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 bg-indigo-600 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-600/35">
            <Database className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              Faculty evaluation <span className="text-indigo-400 font-medium text-sm">Offline Extractor</span>
            </h1>
            <p className="text-xs text-slate-400">Offline Resume Parser & Recruitment Intelligence</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Backend Server:</span>
            <div className="flex items-center gap-1.5 font-medium">
              <span className={`h-2.5 w-2.5 rounded-full ${
                backendStatus === 'connected' ? 'bg-emerald-500 shadow-[0_0_10px_#10b981]' : 
                backendStatus === 'disconnected' ? 'bg-rose-500' : 'bg-amber-500 animate-pulse'
              }`} />
              <span className={
                backendStatus === 'connected' ? 'text-emerald-400' : 
                backendStatus === 'disconnected' ? 'text-rose-400' : 'text-amber-400'
              }>
                {backendStatus === 'connected' ? 'Connected (Port 8000)' : 
                 backendStatus === 'disconnected' ? 'Offline' : 'Connecting...'}
              </span>
            </div>
          </div>

          <button 
            onClick={checkHealth}
            className="text-xs text-slate-400 hover:text-white border border-slate-800 hover:bg-slate-800 px-3 py-1.5 rounded-md transition"
          >
            Retry Connection
          </button>
        </div>
      </header>

      {/* Main content grid */}
      <main className="flex-1 p-6 space-y-6 max-w-7xl w-full mx-auto">
        {/* Stats Section */}
        <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-5 backdrop-blur">
            <div className="flex items-center justify-between text-slate-400 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Total Candidates</span>
              <User className="h-4 w-4 text-indigo-400" />
            </div>
            <p className="text-3xl font-bold text-white">{totalCount}</p>
            <p className="text-xs text-slate-500 mt-1">Stored in SQLite database</p>
          </div>

          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-5 backdrop-blur">
            <div className="flex items-center justify-between text-slate-400 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Doctorates (PhD)</span>
              <GraduationCap className="h-4 w-4 text-emerald-400" />
            </div>
            <p className="text-3xl font-bold text-white">{phdCount}</p>
            <p className="text-xs text-slate-500 mt-1">
              {totalCount > 0 ? `${((phdCount / totalCount) * 100).toFixed(0)}%` : '0%'} of total roster
            </p>
          </div>

          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-5 backdrop-blur">
            <div className="flex items-center justify-between text-slate-400 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Avg. Teaching Experience</span>
              <Calendar className="h-4 w-4 text-sky-400" />
            </div>
            <p className="text-3xl font-bold text-white">{avgTeachingExp} <span className="text-sm font-medium text-slate-400">Yrs</span></p>
            <p className="text-xs text-slate-500 mt-1">Excludes overlaps</p>
          </div>

          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-5 backdrop-blur">
            <div className="flex items-center justify-between text-slate-400 mb-2">
              <span className="text-xs font-semibold uppercase tracking-wider">Avg. Confidence</span>
              <Award className="h-4 w-4 text-amber-400" />
            </div>
            <p className="text-3xl font-bold text-white">{avgConfidence}%</p>
            <p className="text-xs text-slate-500 mt-1">Based on key metadata fields</p>
          </div>
        </section>

        {/* Action Panel */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Uploader Card */}
          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-6 backdrop-blur md:col-span-2 flex flex-col justify-between">
            <div>
              <h2 className="text-lg font-semibold text-white mb-2 flex items-center gap-2">
                <Upload className="h-5 w-5 text-indigo-400" /> Ingest Resume / CV
              </h2>
              <p className="text-slate-400 text-sm mb-4">
                Supports PDF, DOCX, DOC, PNG, and JPG. Automatically applies OCR for scanned files and images using PaddleOCR.
              </p>
            </div>
            
            <div className="border-2 border-dashed border-slate-800 hover:border-indigo-500/50 bg-[#0E1321] rounded-lg p-6 text-center cursor-pointer transition relative">
              <input 
                type="file" 
                onChange={handleUpload}
                disabled={uploading}
                accept=".pdf,.docx,.doc,.png,.jpg,.jpeg"
                className="absolute inset-0 opacity-0 cursor-pointer"
              />
              <div className="flex flex-col items-center gap-2">
                {uploading ? (
                  <>
                    <Loader2 className="h-8 w-8 text-indigo-500 animate-spin" />
                    <p className="text-sm font-medium text-slate-300">Extracting Text & Executing NLP...</p>
                    <p className="text-xs text-slate-500">This might take a moment if OCR is required.</p>
                  </>
                ) : (
                  <>
                    <div className="h-12 w-12 rounded-full bg-slate-800/50 flex items-center justify-center text-slate-400 mb-1">
                      <FileText className="h-6 w-6" />
                    </div>
                    <p className="text-sm font-semibold text-indigo-400">Click to upload or drag file here</p>
                    <p className="text-xs text-slate-500">PDF, DOCX, DOC, JPG, PNG (Max 15MB)</p>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Batch Processing Card */}
          <div className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl p-6 backdrop-blur flex flex-col justify-between">
            <div>
              <h2 className="text-lg font-semibold text-white mb-2 flex items-center gap-2">
                <Compass className="h-5 w-5 text-indigo-400" /> Evaluation Dataset
              </h2>
              <p className="text-slate-400 text-sm mb-4">
                Trigger evaluation parser for all 16 faculty resumes placed in <code className="text-xs text-indigo-300 bg-slate-900 px-1 py-0.5 rounded">test_resumes/</code> directory.
              </p>
            </div>
            
            <div className="space-y-3">
              {batchReport && (
                <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Parsed Successful:</span>
                    <span className="font-bold text-emerald-400">{batchReport.successful} / {batchReport.total_files}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Time Taken:</span>
                    <span className="font-bold text-slate-200">{batchReport.processing_time}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Avg Confidence:</span>
                    <span className="font-bold text-amber-400">{(batchReport.average_confidence * 100).toFixed(0)}%</span>
                  </div>
                </div>
              )}
              
              <button
                onClick={runBatchParse}
                disabled={loading}
                className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-800 text-white font-semibold py-2.5 rounded-lg transition flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/20 text-sm"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Batch Processing...
                  </>
                ) : (
                  <>
                    <Database className="h-4 w-4" /> Run /parse-all
                  </>
                )}
              </button>

              {candidates.length > 0 && (
                <a
                  href={`${API_BASE}/download-excel/consolidated_report.xlsx`}
                  className="w-full bg-emerald-600/90 hover:bg-emerald-700 text-white font-semibold py-2.5 rounded-lg transition flex items-center justify-center gap-2 shadow-lg shadow-emerald-600/20 text-sm cursor-pointer"
                >
                  <FileSpreadsheet className="h-4 w-4" /> Download Consolidated Excel
                </a>
              )}
            </div>
          </div>
        </section>

        {/* Database Candidates Section */}
        <section className="bg-[#161D30]/60 border border-slate-800/80 rounded-xl overflow-hidden backdrop-blur">
          <div className="p-5 border-b border-slate-800/80 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-white">Parsed Candidates</h2>
              <p className="text-xs text-slate-400">View and filter resume extraction details</p>
            </div>

            <div className="flex items-center gap-3">
              {/* Search Bar */}
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search name, location, email..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="bg-[#0B0F19] border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-sm focus:outline-none focus:border-indigo-500 text-slate-200 w-64"
                />
              </div>

              {/* Qualification Filter */}
              <select
                value={filterQual}
                onChange={(e) => setFilterQual(e.target.value)}
                className="bg-[#0B0F19] border border-slate-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-indigo-500 text-slate-300"
              >
                <option value="all">All Qualifications</option>
                <option value="phd">PhD / Doctorate</option>
                <option value="post_graduate">Post Graduate</option>
                <option value="graduate">Graduate Only</option>
              </select>
            </div>
          </div>

          {/* Table */}
          <div className="overflow-x-auto">
            {loading && candidates.length === 0 ? (
              <div className="py-20 flex flex-col items-center justify-center gap-3">
                <Loader2 className="h-10 w-10 text-indigo-500 animate-spin" />
                <p className="text-slate-400 text-sm">Querying candidate directory...</p>
              </div>
            ) : filteredCandidates.length === 0 ? (
              <div className="py-20 text-center">
                <User className="h-10 w-10 text-slate-600 mx-auto mb-2" />
                <p className="text-slate-400 font-semibold">No candidates found</p>
                <p className="text-xs text-slate-600 mt-1">Upload a resume or run the batch parser to populate data.</p>
              </div>
            ) : (
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-900/40 border-b border-slate-800/80 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    <th className="py-3 px-5">ID</th>
                    <th className="py-3 px-5">Candidate Name</th>
                    <th className="py-3 px-5">Qualification</th>
                    <th className="py-3 px-5 text-center">Exp (Yrs)</th>
                    <th className="py-3 px-5 text-center">Teaching Exp</th>
                    <th className="py-3 px-5 text-center">Publications</th>
                    <th className="py-3 px-5 text-center">Research Guided</th>
                    <th className="py-3 px-5">Confidence</th>
                    <th className="py-3 px-5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50 text-sm text-slate-300">
                  {filteredCandidates.map((c) => {
                    // Qualification Tag
                    let qualTag = <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-slate-800 text-slate-400 border border-slate-700">Graduate</span>;
                    if (c.phd) {
                      qualTag = <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/25">Doctorate (PhD)</span>;
                    } else if (c.post_graduate) {
                      qualTag = <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-indigo-500/10 text-indigo-400 border border-indigo-500/25">Post Graduate</span>;
                    }

                    return (
                      <tr key={c.id} className="hover:bg-slate-900/30 transition">
                        <td className="py-3 px-5 font-mono text-slate-500 text-xs">
                          {c.id ? String(c.id).padStart(3, '0') : 'N/A'}
                        </td>
                        <td className="py-3 px-5">
                          <div>
                            <span className="font-semibold text-white block">{c.candidate_name}</span>
                            <span className="text-xs text-slate-500">{c.email || 'No email'}</span>
                          </div>
                        </td>
                        <td className="py-3 px-5">{qualTag}</td>
                        <td className="py-3 px-5 text-center font-semibold text-slate-200">{c.total_experience_years}</td>
                        <td className="py-3 px-5 text-center">
                          <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${c.teaching_experience_years > 0 ? 'bg-sky-500/15 text-sky-400' : 'bg-slate-800 text-slate-500'}`}>
                            {c.teaching_experience_years} Yrs
                          </span>
                        </td>
                        <td className="py-3 px-5 text-center">
                          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-xs font-medium">
                            {c.publication_count}
                          </span>
                        </td>
                        <td className="py-3 px-5 text-center">
                          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-xs font-medium">
                            {c.research_guidance_count}
                          </span>
                        </td>
                        <td className="py-3 px-5">
                          <div className="flex items-center gap-2">
                            <div className="w-16 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                              <div 
                                className={`h-full rounded-full ${
                                  c.confidence_score >= 0.8 ? 'bg-emerald-500' :
                                  c.confidence_score >= 0.5 ? 'bg-amber-500' : 'bg-rose-500'
                                }`} 
                                style={{ width: `${c.confidence_score * 100}%` }}
                              />
                            </div>
                            <span className="text-xs font-mono font-bold text-slate-400">
                              {(c.confidence_score * 100).toFixed(0)}%
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-5 text-right space-x-2">
                          <button
                            onClick={() => viewCandidateDetails(c.id)}
                            className="text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-md transition"
                          >
                            View Details
                          </button>
                          
                          <a
                            href={`${API_BASE}/download-excel/${String(c.id).padStart(3, '0')}.xlsx`}
                            className="inline-flex items-center justify-center p-1.5 bg-slate-800 hover:bg-indigo-600 text-slate-400 hover:text-white rounded-md transition"
                            title="Download Excel Sheet"
                          >
                            <FileSpreadsheet className="h-4 w-4" />
                          </a>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </section>
      </main>

      {/* Slide-over candidate details panel */}
      {selectedCandidate && (
        <div className="fixed inset-0 z-50 overflow-hidden" aria-labelledby="slide-over-title" role="dialog" aria-modal="true">
          <div className="absolute inset-0 overflow-hidden">
            {/* Modal backdrop */}
            <div 
              onClick={() => setSelectedCandidate(null)}
              className="absolute inset-0 bg-[#060810]/70 backdrop-blur-sm transition-opacity" 
            />

            <div className="pointer-events-none fixed inset-y-0 right-0 flex max-w-full pl-10">
              <div className="pointer-events-auto w-screen max-w-2xl border-l border-slate-800 bg-[#0F1423] p-6 text-slate-300 flex flex-col justify-between shadow-2xl">
                {/* Drawer header */}
                <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                  <div className="flex items-center gap-3">
                    <div className="h-12 w-12 rounded-full bg-indigo-600/20 text-indigo-400 flex items-center justify-center font-bold text-lg">
                      {selectedCandidate.candidate_name.charAt(0)}
                    </div>
                    <div>
                      <h2 className="text-xl font-bold text-white leading-tight">{selectedCandidate.candidate_name}</h2>
                      <p className="text-xs text-indigo-400 flex items-center gap-1.5 mt-0.5">
                        <Award className="h-3.5 w-3.5" /> 
                        {selectedCandidate.phd ? 'Doctorate (PhD)' : selectedCandidate.post_graduate ? 'Post Graduate' : 'Graduate'}
                      </p>
                    </div>
                  </div>
                  
                  <button 
                    onClick={() => setSelectedCandidate(null)}
                    className="p-1 rounded-md hover:bg-slate-800 text-slate-400 hover:text-white transition"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                {/* Drawer body */}
                <div className="flex-1 overflow-y-auto py-6 pr-1 space-y-6">
                  {/* Confidence Banner */}
                  <div className="flex items-center justify-between bg-slate-900/60 border border-slate-800/80 rounded-xl p-4">
                    <div className="text-xs">
                      <span className="text-slate-400 block uppercase font-bold tracking-wider mb-1">Extraction Confidence</span>
                      <p className="text-slate-300">Extracted from {selectedCandidate.original_filename || 'uploaded document'}</p>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <div className="text-right">
                        <span className="text-xl font-bold font-mono text-white">{(selectedCandidate.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                      <div className={`h-8 w-8 rounded-full flex items-center justify-center ${
                        selectedCandidate.confidence_score >= 0.8 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'
                      }`}>
                        <CheckCircle className="h-5 w-5" />
                      </div>
                    </div>
                  </div>

                  {/* Contact Info Grid */}
                  <div className="grid grid-cols-2 gap-4 text-xs">
                    <div className="bg-[#151B2E] border border-slate-800/40 rounded-lg p-3 flex items-start gap-2.5">
                      <Mail className="h-4 w-4 text-indigo-400 shrink-0" />
                      <div>
                        <span className="text-slate-400 font-semibold block mb-0.5">Email Address</span>
                        <a href={`mailto:${selectedCandidate.email}`} className="text-white hover:underline break-all">{selectedCandidate.email || 'N/A'}</a>
                      </div>
                    </div>

                    <div className="bg-[#151B2E] border border-slate-800/40 rounded-lg p-3 flex items-start gap-2.5">
                      <Phone className="h-4 w-4 text-indigo-400 shrink-0" />
                      <div>
                        <span className="text-slate-400 font-semibold block mb-0.5">Phone Number</span>
                        <span className="text-white">{selectedCandidate.phone || 'N/A'}</span>
                      </div>
                    </div>

                    <div className="bg-[#151B2E] border border-slate-800/40 rounded-lg p-3 flex items-start gap-2.5">
                      <MapPin className="h-4 w-4 text-indigo-400 shrink-0" />
                      <div>
                        <span className="text-slate-400 font-semibold block mb-0.5">Location</span>
                        <span className="text-white">{selectedCandidate.location || 'N/A'}</span>
                      </div>
                    </div>

                    <div className="bg-[#151B2E] border border-slate-800/40 rounded-lg p-3 flex flex-col justify-center gap-1.5">
                      <div className="flex items-center gap-2">
                        <Linkedin className="h-3.5 w-3.5 text-indigo-400" />
                        {selectedCandidate.linkedin ? (
                          <a href={selectedCandidate.linkedin} target="_blank" rel="noreferrer" className="text-xs text-white hover:underline">LinkedIn Profile</a>
                        ) : <span className="text-slate-500">LinkedIn: N/A</span>}
                      </div>

                      <div className="flex items-center gap-2">
                        <Github className="h-3.5 w-3.5 text-indigo-400" />
                        {selectedCandidate.github ? (
                          <a href={selectedCandidate.github} target="_blank" rel="noreferrer" className="text-xs text-white hover:underline">GitHub Profile</a>
                        ) : <span className="text-slate-500">GitHub: N/A</span>}
                  </div>

                  {/* Academic CV Evaluation Report */}
                  {selectedCandidate.evaluation_report && (() => {
                    try {
                      const report = JSON.parse(selectedCandidate.evaluation_report);
                      return (
                        <div className="bg-slate-900/40 border border-slate-800/80 rounded-xl p-4 space-y-3.5 text-xs">
                          <h4 className="font-bold text-white uppercase tracking-wider text-[11px] text-indigo-400 flex items-center gap-1.5">
                            <CheckCircle className="h-3.5 w-3.5" /> Academic CV Evaluation Report
                          </h4>
                          
                          <div className="grid grid-cols-4 gap-2">
                            <div className="bg-slate-950/40 border border-slate-900 rounded-lg p-2.5 text-center">
                              <span className="text-[10px] text-slate-400 block mb-0.5">Name Acc.</span>
                              <span className="font-bold font-mono text-white text-sm">{report.candidate_name_accuracy}</span>
                            </div>
                            <div className="bg-slate-950/40 border border-slate-900 rounded-lg p-2.5 text-center">
                              <span className="text-[10px] text-slate-400 block mb-0.5">Edu Acc.</span>
                              <span className="font-bold font-mono text-white text-sm">{report.education_accuracy}</span>
                            </div>
                            <div className="bg-slate-950/40 border border-slate-900 rounded-lg p-2.5 text-center">
                              <span className="text-[10px] text-slate-400 block mb-0.5">Exp Acc.</span>
                              <span className="font-bold font-mono text-white text-sm">{report.experience_accuracy}</span>
                            </div>
                            <div className="bg-slate-950/40 border border-slate-900 rounded-lg p-2.5 text-center">
                              <span className="text-[10px] text-slate-400 block mb-0.5">Pub Acc.</span>
                              <span className="font-bold font-mono text-white text-sm">{report.publication_accuracy}</span>
                            </div>
                          </div>

                          <div className="flex items-center justify-between text-slate-300 bg-slate-950/30 p-2 rounded-lg border border-slate-900/60">
                            <span>Invalid Records Removed:</span>
                            <span className="font-bold font-mono text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded text-[11px]">
                              {report.invalid_records_removed} records
                            </span>
                          </div>

                          {report.failure_reasons?.length > 0 && (
                            <div className="space-y-1.5">
                              <span className="text-[10px] text-slate-400 block uppercase font-bold tracking-wider">Extraction Issues & Notes</span>
                              <ul className="space-y-1 list-disc pl-4 text-[11px] text-slate-400">
                                {report.failure_reasons.map((reason, idx) => (
                                  <li key={idx} className="leading-relaxed">{reason}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      );
                    } catch (e) {
                      return null;
                    }
                  })()}

                  {/* Subject Expertise & Skills */}
                  <div>
                    <h3 className="text-sm font-bold text-white border-b border-slate-800 pb-2 mb-3 flex items-center gap-2">
                      <Compass className="h-4 w-4 text-indigo-400" /> Subject Expertise & Skills
                    </h3>
                    
                    <div className="space-y-3">
                      {selectedCandidate.subject_expertise?.length > 0 && (
                        <div>
                          <span className="text-xs text-slate-400 block mb-1.5 font-semibold">Academic Expertise:</span>
                          <div className="flex flex-wrap gap-1.5">
                            {selectedCandidate.subject_expertise.map((exp, i) => (
                              <span key={i} className="text-xs px-2.5 py-1 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/25">
                                {exp}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {selectedCandidate.skills?.length > 0 && (
                        <div>
                          <span className="text-xs text-slate-400 block mb-1.5 font-semibold">Technical & Professional Skills:</span>
                          <div className="flex flex-wrap gap-1.5">
                            {selectedCandidate.skills.map((skill, i) => (
                              <span key={i} className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                                {skill}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Education */}
                  <div>
                    <h3 className="text-sm font-bold text-white border-b border-slate-800 pb-2 mb-3 flex items-center gap-2">
                      <GraduationCap className="h-4 w-4 text-indigo-400" /> Education History
                    </h3>

                    {selectedCandidate.education?.length > 0 ? (
                      <div className="space-y-3">
                        {selectedCandidate.education.map((ed, i) => (
                          <div key={i} className="bg-slate-900/40 border border-slate-800/80 rounded-lg p-3 text-xs flex justify-between items-start">
                            <div>
                              <span className="font-bold text-white text-sm block">{ed.degree}</span>
                              <span className="text-slate-400 mt-0.5 block">{ed.institution}</span>
                            </div>
                            <div className="text-right">
                              <span className="px-2 py-0.5 rounded bg-slate-800 text-indigo-400 font-mono text-[11px]">{ed.passing_year}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No education history extracted.</p>
                    )}
                  </div>

                  {/* Experience */}
                  <div>
                    <h3 className="text-sm font-bold text-white border-b border-slate-800 pb-2 mb-3 flex items-center gap-2">
                      <Calendar className="h-4 w-4 text-indigo-400" /> Work & Teaching Experience
                    </h3>

                    {selectedCandidate.experience?.length > 0 ? (
                      <div className="space-y-3">
                        {selectedCandidate.experience.map((exp, i) => (
                          <div key={i} className="bg-[#151B2E] border border-slate-800/50 rounded-lg p-3 text-xs space-y-2">
                            <div className="flex justify-between items-start">
                              <div>
                                <span className="font-bold text-white text-sm flex items-center gap-2">
                                  {exp.designation}
                                  {exp.is_teaching && (
                                    <span className="px-1.5 py-0.5 rounded text-[10px] bg-sky-500/10 text-sky-400 border border-sky-500/25">Teaching Role</span>
                                  )}
                                </span>
                                <span className="text-slate-400 block mt-0.5">{exp.organization}</span>
                              </div>
                              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 font-mono text-[11px]">
                                {exp.start_date} - {exp.end_date}
                              </span>
                            </div>
                            <p className="text-slate-500 border-l border-indigo-500/30 pl-2 leading-relaxed text-[11px] italic">
                              {exp.description}
                            </p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500 italic">No work experience extracted.</p>
                    )}
                  </div>

                  {/* Research & Publications */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {/* Publications */}
                    <div>
                      <h4 className="text-xs font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-1.5 mb-2">
                        Publications ({selectedCandidate.publication_count})
                      </h4>
                      {selectedCandidate.publications?.length > 0 ? (
                        <div className="space-y-2 max-h-48 overflow-y-auto">
                          {selectedCandidate.publications.map((pub, i) => (
                            <div key={i} className="bg-slate-900/60 rounded p-2 text-xs border border-slate-800/40">
                              <span className="text-slate-200 font-medium block leading-tight">{pub.title}</span>
                              <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                                <span>{pub.journal_conference}</span>
                                <span>{pub.year}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[11px] text-slate-500 italic">No research papers detected.</p>
                      )}
                    </div>

                    {/* Research Guidance */}
                    <div>
                      <h4 className="text-xs font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-1.5 mb-2">
                        Research Guidance ({selectedCandidate.research_guidance_count})
                      </h4>
                      {selectedCandidate.research_guidance?.length > 0 ? (
                        <div className="space-y-2">
                          {selectedCandidate.research_guidance.map((rg, i) => (
                            <div key={i} className="bg-slate-900/60 rounded p-2 text-xs border border-slate-800/40">
                              <div className="flex justify-between font-bold text-white mb-0.5">
                                <span>{rg.degree_level} level</span>
                                <span className="text-indigo-400">{rg.student_count} guided</span>
                              </div>
                              <p className="text-[11px] text-slate-500 leading-tight">{rg.details}</p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[11px] text-slate-500 italic">No supervisor record detected.</p>
                      )}
                    </div>
                  </div>

                  {/* Certifications & Extracurriculars */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {/* Certifications */}
                    <div>
                      <h4 className="text-xs font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-1.5 mb-2">
                        Certifications
                      </h4>
                      {selectedCandidate.certifications?.length > 0 ? (
                        <div className="space-y-1.5">
                          {selectedCandidate.certifications.map((cert, i) => (
                            <div key={i} className="text-xs flex flex-col p-1.5 bg-slate-900/40 rounded border border-slate-800/40">
                              <span className="text-white font-medium">{cert.title}</span>
                              <span className="text-[10px] text-slate-500 mt-0.5">Issuer: {cert.issuing_org}</span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[11px] text-slate-500 italic">No certifications listed.</p>
                      )}
                    </div>

                    {/* Extracurricular Activities */}
                    <div>
                      <h4 className="text-xs font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-1.5 mb-2">
                        Extracurriculars
                      </h4>
                      {selectedCandidate.extracurricular_activities?.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {selectedCandidate.extracurricular_activities.map((act, i) => (
                            <span key={i} className="text-[11px] px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                              {act}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="text-[11px] text-slate-500 italic">No extracurricular flags found.</p>
                      )}
                    </div>
                  </div>
                </div>

                {/* Drawer Footer Actions */}
                <div className="border-t border-slate-800 pt-4 flex gap-3">
                  <a
                    href={`${API_BASE}/download-excel/${String(selectedCandidate.id).padStart(3, '0')}.xlsx`}
                    className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold py-2.5 rounded-lg transition flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/20"
                  >
                    <FileDown className="h-4.5 w-4.5" /> Download Excel Report
                  </a>
                  
                  <button
                    onClick={() => setSelectedCandidate(null)}
                    className="flex-1 bg-slate-800 hover:bg-slate-700 text-white font-semibold py-2.5 rounded-lg transition border border-slate-700"
                  >
                    Close Profile
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
