import { useState, useCallback, useEffect } from 'react';
import { 
  FileText, 
  Save, 
  Settings, 
  BarChart3, 
  TrendingUp, 
  Target, 
  Activity, 
  Zap, 
  GitBranch,
  Microscope,
  Dna,
  Atom,
  CircuitBoard,
  CheckCircle,
  Wifi,
  WifiOff
} from 'lucide-react';
import { FileUpload } from './components/FileUpload';
import { AnalysisResults } from './components/AnalysisResults';
import { ValidationResults } from './components/ValidationResults';
import { ApiService } from './services/api';

interface UploadedFile {
  name: string;
  size: string;
  originalCount: number;
  filteredCount: number;
  filteredPath: string;
  invalidRecords?: Array<{
    id: string;
    errors: string[];
  }>;
}

interface AnalysisResult {
  id: string;
  name: string;
  status: 'completed' | 'running' | 'error';
  resultType: 'plot' | 'csv' | 'txt';
  downloadUrl?: string;
  blob?: Blob;
  filename?: string;
  error?: string;
  tableData?: { [key: string]: string | number }; // Add this line
  plotBlob?: Blob;
  plotFilename?: string;
}

function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [selectedAnalyses, setSelectedAnalyses] = useState<string[]>([]);
  const [uploadedFile, setUploadedFile] = useState<UploadedFile | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string>('');
  const [analysisResults, setAnalysisResults] = useState<AnalysisResult[]>([]);
  const [isRunningAnalyses, setIsRunningAnalyses] = useState(false);
  const [backendConnected, setBackendConnected] = useState<boolean | null>(null);
  const [viewedResult, setViewedResult] = useState<AnalysisResult | null>(null);

  // Check backend connectivity on mount
  useEffect(() => {
    const checkBackend = async () => {
      const isConnected = await ApiService.checkBackendStatus();
      setBackendConnected(isConnected);
    };
    
    checkBackend();
    // Check every 30 seconds
    const interval = setInterval(checkBackend, 30000);
    return () => clearInterval(interval);
  }, []);

  const analyses = [
    { 
      id: 'gc', 
      name: 'GC Content Analysis', 
      icon: BarChart3, 
      description: 'Comprehensive GC content distribution and codon position analysis', 
      resultType: 'csv' as const,
      note: 'Includes overall GC%, GC1%, GC2%, GC3% analysis'
    },
    { 
      id: 'nucleotide', 
      name: 'Nucleotide Composition', 
      icon: BarChart3, 
      description: 'Complete nucleotide composition analysis with codon position breakdown', 
      resultType: 'csv' as const,
      note: 'Combined with GC analysis - provides detailed base composition'
    },
    { 
      id: 'enc', 
      name: 'ENC Plot', 
      icon: TrendingUp, 
      description: 'Effective number of codons analysis', 
      resultType: 'plot' as const,
      note: 'Visual plot output'
    },
    { 
      id: 'coa', 
      name: 'COA', 
      icon: Target, 
      description: 'Correspondence analysis of codon usage', 
      resultType: 'plot' as const,
      note: 'Visual plot output'
    },
    { 
      id: 'rscu', 
      name: 'RSCU / Optimal Codon', 
      icon: Activity, 
      description: 'Relative synonymous codon usage analysis', 
      resultType: 'csv' as const,
      note: 'Data table output'
    },
    { 
      id: 'pr2', 
      name: 'PR2 Bias', 
      icon: Zap, 
      description: 'Parity rule 2 bias analysis', 
      resultType: 'plot' as const,
      note: 'Visual plot output'
    },
    { 
      id: 'neutrality', 
      name: 'Neutrality Plot', 
      icon: GitBranch, 
      description: 'Neutrality plot analysis for evolutionary pressure', 
      resultType: 'plot' as const,
      note: 'Visual plot output'
    }
  ];

  const handleFileUpload = useCallback(async (file: File) => {
    setIsUploading(true);
    setUploadError('');
    
    try {
      const response = await ApiService.uploadFasta(file);
      
      if (response.success) {
        setUploadedFile({
          name: file.name,
          size: response.file_size || `${(file.size / 1024 / 1024).toFixed(1)} MB`,
          originalCount: response.original_count || 0,
          filteredCount: response.filtered_count || 0,
          filteredPath: response.filtered_path || '',
          invalidRecords: response.invalid_records || []
        });
        setCurrentStep(2);
      } else {
        setUploadError(response.message || 'Upload failed');
      }
    } catch (error) {
      setUploadError(error instanceof Error ? error.message : 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  }, []);

  const toggleAnalysis = (analysisId: string) => {
    setSelectedAnalyses(prev => 
      prev.includes(analysisId)
        ? prev.filter(id => id !== analysisId)
        : [...prev, analysisId]
    );
  };

  const runAnalyses = useCallback(async () => {
    if (selectedAnalyses.length === 0) return;

    setIsRunningAnalyses(true);
    setCurrentStep(5);

    // Initialize results with running status
    const initialResults: AnalysisResult[] = selectedAnalyses.map(analysisId => {
      const analysis = analyses.find(a => a.id === analysisId);
      return {
        id: analysisId,
        name: analysis?.name || analysisId,
        status: 'running' as const,
        resultType: analysis?.resultType || 'csv' as const
      };
    });

    setAnalysisResults(initialResults);

    for (const analysisId of selectedAnalyses) {
      try {

        // --- Custom logic for GC analysis ---
        
        if (analysisId === 'gc') {
          const response = await ApiService.runGCAnalysis(uploadedFile!.filteredPath);
          let tableData: { [key: string]: string } | undefined = undefined;
          if (response.success && response.csv) {
            // Parse CSV (assumes two lines: header and data)
            const [headerLine, dataLine] = response.csv.trim().split('\n');
            const headers = headerLine.split(',');
            const values = dataLine.split(',');
            tableData = {};
            headers.forEach((h: string, i: number) => {
              tableData![h] = values[i];
            });
          }
          setAnalysisResults(prev => prev.map(result =>
            result.id === analysisId
              ? {
                  ...result,
                  status: response.success ? 'completed' : 'error',
                  blob: new Blob([response.csv], { type: 'text/csv' }),
                  filename: 'gc_content_analysis.csv',
                  error: response.success ? undefined : response.message,
                  tableData, // Add this
                }
              : result
          ));
          continue;
        }

        // --- Custom logic for Nucleotide Composition analysis ---
        if (analysisId === 'nucleotide') {
          const response = await ApiService.runNucleotideAnalysis(uploadedFile!.filteredPath);
          setAnalysisResults(prev => prev.map(result =>
            result.id === analysisId
              ? {
                  ...result,
                  status: response.success ? 'completed' : 'error',
                  blob: new Blob([response.csv], { type: 'text/csv' }),
                  filename: 'nucleotide_composition.csv',
                  error: response.success ? undefined : response.message,
                  tableData: response.table_data,
                }
              : result
          ));
          continue;
        }

        // --- Custom logic for PR2 analysis ---
        if (analysisId === 'pr2') {
          try {
            const blob = await ApiService.runPR2Analysis(uploadedFile!.filteredPath);
            setAnalysisResults(prev => prev.map(result =>
              result.id === analysisId
                ? {
                    ...result,
                    status: 'completed' as const,
                    blob,
                    filename: 'pr2_plot.png',
                    resultType: 'plot'
                  }
                : result
            ));
          } catch (error) {
            setAnalysisResults(prev => prev.map(result =>
              result.id === analysisId
                ? {
                    ...result,
                    status: 'error' as const,
                    error: error instanceof Error ? error.message : 'Analysis failed'
                  }
                : result
            ));
          }
          continue;
        }

        // --- Custom logic for ENC analysis ---
        if (analysisId === 'enc') {
          const response = await ApiService.runENCAnalysis(uploadedFile!.filteredPath);

          // Convert base64 images to Blob (do this BEFORE setAnalysisResults)
          let plotBlob: Blob | undefined = undefined;
          if (response.enc_plot) {
            const byteCharacters = atob(response.enc_plot);
            const byteNumbers = new Array(byteCharacters.length);
            for (let i = 0; i < byteCharacters.length; i++) {
              byteNumbers[i] = byteCharacters.charCodeAt(i);
            }
            plotBlob = new Blob([new Uint8Array(byteNumbers)], { type: 'image/png' });
          }

          let freqPlotBlob: Blob | undefined = undefined;
          if (response.freq_plot) {
            const byteCharacters = atob(response.freq_plot);
            const byteNumbers = new Array(byteCharacters.length);
            for (let i = 0; i < byteCharacters.length; i++) {
              byteNumbers[i] = byteCharacters.charCodeAt(i);
            }
            freqPlotBlob = new Blob([new Uint8Array(byteNumbers)], { type: 'image/png' });
          }

          setAnalysisResults(prev => prev.map(result =>
            result.id === analysisId
              ? {
                  ...result,
                  status: response.success ? 'completed' : 'error',
                  blob: new Blob([response.enc_csv], { type: 'text/csv' }),
                  filename: `${response.species}_ENC_data.csv`,
                  plotBlob,
                  plotFilename: `${response.species}_ENC_GC3s_plot.png`,
                  freqBlob: new Blob([response.freq_csv], { type: 'text/csv' }),
                  freqFilename: `Amaranthus_ENC_Frequency_Distribution.csv`,
                  freqPlotBlob,
                  freqPlotFilename: `Amaranthus_ENC_Frequency_Distribution_Final.png`,
                  error: response.success ? undefined : response.message,
                }
              : result
          ));
          continue;
        }

        // --- Custom logic for Neutrality analysis ---
        if (analysisId === 'neutrality') {
  const response = await ApiService.runNeutralityAnalysis(uploadedFile!.filteredPath);
  let plotBlob: Blob | undefined = undefined;
  if (response.plot) { // <-- use 'plot' not 'neutrality_plot'
    const byteCharacters = atob(response.plot);
    const byteNumbers = new Array(byteCharacters.length);
    for (let i = 0; i < byteCharacters.length; i++) {
      byteNumbers[i] = byteCharacters.charCodeAt(i);
    }
    plotBlob = new Blob([new Uint8Array(byteNumbers)], { type: 'image/png' });
  }
  setAnalysisResults(prev => prev.map(result =>
    result.id === analysisId
      ? {
          ...result,
          status: response.success ? 'completed' : 'error',
          plotBlob,
          plotFilename: response.filename,
          error: response.success ? undefined : response.message,
        }
      : result
  ));
  continue;
}

        // --- Default handler for other analyses ---
        const response = await ApiService.runAnalysis(analysisId);
        setAnalysisResults(prev => prev.map(result =>
          result.id === analysisId
            ? {
                ...result,
                status: 'completed' as const,
                blob: response.blob,
                filename: response.filename,
                downloadUrl: response.download_url
              }
            : result
        ));
      } catch (error) {
        setAnalysisResults(prev => prev.map(result =>
          result.id === analysisId
            ? {
                ...result,
                status: 'error' as const,
                error: error instanceof Error ? error.message : 'Analysis failed'
              }
            : result
        ));
      }
    }

    setIsRunningAnalyses(false);
  }, [selectedAnalyses, analyses, uploadedFile]);

  const handleDownload = useCallback((result: AnalysisResult) => {
    if (result.blob && result.filename) {
      ApiService.downloadFile(result.blob, result.filename);
    }
  }, []);

  

  const StepIndicator = ({ step, title, isActive, isCompleted }: { 
    step: number; 
    title: string; 
    isActive: boolean; 
    isCompleted: boolean; 
  }) => (
    <div className={`flex items-center space-x-3 ${isActive ? 'text-green-600' : isCompleted ? 'text-green-500' : 'text-gray-400'}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
        isActive ? 'bg-green-600 text-white' : 
        isCompleted ? 'bg-green-500 text-white' : 
        'bg-gray-200 text-gray-500'
      }`}>
        {step}
      </div>
      <span className="text-sm font-medium">{title}</span>
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-green-600 rounded-lg flex items-center justify-center">
                <Dna className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">Fastaa!</h1>
                <p className="text-sm text-gray-500">Codon Usage Analysis Platform</p>
              </div>
            </div>
            <div className="hidden md:flex items-center space-x-6 text-gray-400">
              <Microscope className="w-8 h-8" />
              <Atom className="w-8 h-8" />
              <CircuitBoard className="w-8 h-8" />
            </div>
          </div>
        </div>
      </header>

      {/* Step Progress */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-8">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
            <StepIndicator step={1} title="Upload FASTA" isActive={currentStep === 1} isCompleted={currentStep > 1} />
            <div className="hidden md:block w-12 h-px bg-gray-200"></div>
            <StepIndicator step={2} title="Validate CDS" isActive={currentStep === 2} isCompleted={currentStep > 2} />
            <div className="hidden md:block w-12 h-px bg-gray-200"></div>
            <StepIndicator step={3} title="Save Filtered" isActive={currentStep === 3} isCompleted={currentStep > 3} />
            <div className="hidden md:block w-12 h-px bg-gray-200"></div>
            <StepIndicator step={4} title="Select Analyses" isActive={currentStep === 4} isCompleted={currentStep > 4} />
            <div className="hidden md:block w-12 h-px bg-gray-200"></div>
            <StepIndicator step={5} title="Run Analysis" isActive={currentStep === 5} isCompleted={false} />
          </div>
        </div>

        {/* Step Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2">
            {currentStep === 1 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
                <FileUpload 
                  onFileUpload={handleFileUpload}
                  isUploading={isUploading}
                  error={uploadError}
                />
              </div>
            )}

            {currentStep === 2 && uploadedFile && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
                <div className="text-center mb-8">
                  <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <CheckCircle className="w-8 h-8 text-green-600" />
                  </div>
                  <h2 className="text-xl font-semibold text-gray-900 mb-2">CDS Validation Complete</h2>
                  <p className="text-gray-500">Your sequences have been processed and validated</p>
                </div>
                
                <ValidationResults
                  originalCount={uploadedFile.originalCount}
                  filteredCount={uploadedFile.filteredCount}
                  invalidRecords={uploadedFile.invalidRecords}
                  onContinue={() => setCurrentStep(3)}
                  onShowDetails={() => {
                    // Could implement a detailed validation report modal
                    console.log('Show validation details:', uploadedFile.invalidRecords);
                  }}
                />
              </div>
            )}

            {currentStep === 3 && uploadedFile && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
                <div className="text-center">
                  <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Save className="w-8 h-8 text-green-600" />
                  </div>
                  <h2 className="text-xl font-semibold text-gray-900 mb-2">Filtered Data Ready</h2>
                  <p className="text-gray-500 mb-8">Your validated sequences are ready for analysis</p>
                  
                  <div className="bg-green-50 rounded-lg p-6 mb-6">
                    <div className="flex items-center justify-center space-x-4">
                      <FileText className="w-8 h-8 text-green-600" />
                      <div className="text-left">
                        <p className="text-sm font-medium text-green-900">input_for_analysis.txt</p>
                        <p className="text-xs text-green-600">{uploadedFile.filteredCount} valid CDS sequences • {uploadedFile.size}</p>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center justify-center space-x-4">
                    <button 
                      onClick={() => setCurrentStep(4)}
                      className="bg-green-600 text-white px-8 py-3 rounded-lg font-medium hover:bg-green-700 transition-colors"
                    >
                      Select Analyses
                    </button>
                    <button 
                      onClick={() => setCurrentStep(2)}
                      className="text-gray-600 px-8 py-3 rounded-lg font-medium hover:bg-gray-100 transition-colors"
                    >
                      Back
                    </button>
                  </div>
                </div>
              </div>
            )}

            {currentStep === 4 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
                <div className="text-center mb-8">
                  <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Settings className="w-8 h-8 text-green-600" />
                  </div>
                  <h2 className="text-xl font-semibold text-gray-900 mb-2">Select Analyses</h2>
                  <p className="text-gray-500">Choose which analyses you want to run on your sequences</p>
                </div>
                
                <div className="grid grid-cols-1 gap-4 mb-8">
                  {analyses.map((analysis) => {
                    const Icon = analysis.icon;
                    const isSelected = selectedAnalyses.includes(analysis.id);
                    
                    return (
                      <div
                        key={analysis.id}
                        onClick={() => toggleAnalysis(analysis.id)}
                        className={`border rounded-lg p-4 cursor-pointer transition-all ${
                          isSelected 
                            ? 'border-green-500 bg-green-50' 
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div className="flex items-start space-x-4">
                          <div className={`w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0 ${
                            isSelected ? 'bg-green-600' : 'bg-gray-100'
                          }`}>
                            <Icon className={`w-6 h-6 ${isSelected ? 'text-white' : 'text-gray-600'}`} />
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center justify-between">
                              <h3 className="font-medium text-gray-900">{analysis.name}</h3>
                              <span className={`px-2 py-1 rounded text-xs font-medium ${
                                analysis.resultType === 'plot' 
                                  ? 'bg-blue-100 text-blue-800' 
                                  : 'bg-purple-100 text-purple-800'
                              }`}>
                                {analysis.resultType === 'plot' ? 'Plot' : 'Data'}
                              </span>
                            </div>
                            <p className="text-sm text-gray-500 mt-1">{analysis.description}</p>
                            <p className="text-xs text-gray-400 mt-2">{analysis.note}</p>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
                
                <div className="flex items-center justify-center space-x-4">
                  <button 
                    onClick={runAnalyses}
                    disabled={selectedAnalyses.length === 0}
                    className="bg-green-600 text-white px-8 py-3 rounded-lg font-medium hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Run Selected Analyses ({selectedAnalyses.length})
                  </button>
                  <button 
                    onClick={() => setCurrentStep(3)}
                    className="text-gray-600 px-8 py-3 rounded-lg font-medium hover:bg-gray-100 transition-colors"
                  >
                    Back
                  </button>
                </div>
              </div>
            )}

            {currentStep === 5 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-8">
                <div className="text-center mb-8">
                  <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Activity className="w-8 h-8 text-green-600" />
                  </div>
                  <h2 className="text-xl font-semibold text-gray-900 mb-2">Analysis Results</h2>
                  <p className="text-gray-500">
                    {isRunningAnalyses ? 'Running your selected analyses...' : 'Your analyses have been completed'}
                  </p>
                </div>
                
                <AnalysisResults 
                  results={analysisResults}
                  onDownload={handleDownload}
                  onView={setViewedResult} // <-- This enables the "View" button to work!
                />
                
                {!isRunningAnalyses && (
                  <div className="flex items-center justify-center space-x-4 mt-8">
                    <button 
                      onClick={() => setCurrentStep(4)}
                      className="text-gray-600 px-8 py-3 rounded-lg font-medium hover:bg-gray-100 transition-colors"
                    >
                      Run More Analyses
                    </button>
                    <button 
                      onClick={() => {
                        setCurrentStep(1);
                        setUploadedFile(null);
                        setSelectedAnalyses([]);
                        setAnalysisResults([]);
                      }}
                      className="bg-green-600 text-white px-8 py-3 rounded-lg font-medium hover:bg-green-700 transition-colors"
                    >
                      Start New Analysis
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="font-semibold text-gray-900 mb-4">Quick Stats</h3>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Total Sequences</span>
                  <span className="font-medium text-gray-900">
                    {uploadedFile?.originalCount || '-'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Valid CDS</span>
                  <span className="font-medium text-green-600">
                    {uploadedFile?.filteredCount || '-'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">File Size</span>
                  <span className="font-medium text-gray-900">
                    {uploadedFile?.size || '-'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Selected Analyses</span>
                  <span className="font-medium text-blue-600">
                    {selectedAnalyses.length}
                  </span>
                </div>
                {uploadedFile?.invalidRecords && uploadedFile.invalidRecords.length > 0 && (
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Invalid Sequences</span>
                    <span className="font-medium text-amber-600">
                      {uploadedFile.invalidRecords.length}
                    </span>
                  </div>
                )}
              </div>
            </div>

            <div className="bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl border border-green-100 p-6">
              <div className="flex items-center space-x-3 mb-4">
                <Dna className="w-6 h-6 text-green-600" />
                <h3 className="font-semibold text-gray-900">About Fastaa</h3>
              </div>
              <p className="text-sm text-gray-600 leading-relaxed">
                Comprehensive codon usage analysis platform for genomic research and bioinformatics workflows.
              </p>
            </div>

            {/* Backend Status Indicator */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="font-semibold text-gray-900 mb-4">Backend Status</h3>
              <div className="flex items-center space-x-2">
                {backendConnected === null ? (
                  <>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse"></div>
                    <span className="text-sm text-gray-600">Checking connection...</span>
                  </>
                ) : backendConnected ? (
                  <>
                    <Wifi className="w-4 h-4 text-green-500" />
                    <span className="text-sm text-green-600">Flask API Connected</span>
                  </>
                ) : (
                  <>
                    <WifiOff className="w-4 h-4 text-red-500" />
                    <span className="text-sm text-red-600">Backend Disconnected</span>
                  </>
                )}
              </div>
              <p className="text-xs text-gray-400 mt-2">
                Endpoint: http://localhost:5000
              </p>
              {!backendConnected && backendConnected !== null && (
                <div className="mt-3 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
                  Make sure your Flask server is running on port 5000
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-100 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex items-center justify-center space-x-8 text-gray-400">
            <Microscope className="w-8 h-8" />
            <Dna className="w-8 h-8" />
            <Atom className="w-8 h-8" />
            <CircuitBoard className="w-8 h-8" />
          </div>
          <div className="text-center mt-6">
            <p className="text-sm text-gray-500">
              Fastaa © 2025 • Advanced Codon Usage Analysis Platform
            </p>
          </div>
        </div>
      </footer>

      {/* Result Viewer Modal */}
      {viewedResult && viewedResult.plotBlob && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-lg p-4 max-w-lg w-full relative">
            <button
              onClick={() => setViewedResult(null)}
              className="absolute top-2 right-2 text-gray-500 hover:text-gray-700"
            >
              ✕
            </button>
            <h2 className="text-lg font-semibold mb-2">{viewedResult.plotFilename}</h2>
            <img
              src={URL.createObjectURL(viewedResult.plotBlob)}
              alt="Plot"
              className="w-full h-auto rounded"
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default App;