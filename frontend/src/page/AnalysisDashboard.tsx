import { useState } from 'react';
import { ApiService, UploadResponse, AnalysisResponse } from '../services/api'
import { FileUpload } from '../components/FileUpload';
import { ValidationResults } from '../components/ValidationResults';
import { AnalysisResults } from '../components/AnalysisResults';

export default function AnalysisDashboard() {
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const [validationResult, setValidationResult] = useState<UploadResponse | null>(null);
  const [analysisResults, setAnalysisResults] = useState<any[]>([]);

  const handleFileUpload = async (file: File) => {
    setUploading(true);
    setUploadError('');
    try {
      const response = await ApiService.uploadFasta(file);
      setValidationResult(response);
      setAnalysisResults([]); // Clear any previous results
    } catch (error) {
      setUploadError('File upload failed. Please check your file format.');
    } finally {
      setUploading(false);
    }
  };

  const handleRunAnalysis = async (type: string) => {
    const id = `${type}-${Date.now()}`;
    setAnalysisResults(prev => [...prev, { id, name: type.toUpperCase(), status: 'running', resultType: '' }]);

    try {
      const result: AnalysisResponse = await ApiService.runAnalysis(type);
      setAnalysisResults(prev =>
        prev.map(r =>
          r.id === id
            ? { ...r, status: 'completed', resultType: result.result_type, ...result }
            : r
        )
      );
    } catch (error) {
      setAnalysisResults(prev =>
        prev.map(r =>
          r.id === id ? { ...r, status: 'error', error: 'Analysis failed' } : r
        )
      );
    }
  };

  const handleDownload = (result: any) => {
    if (result.blob && result.filename) {
      ApiService.downloadFile(result.blob, result.filename);
    }
  };

  const handleView = (result: any) => {
    // Open plot in a new tab
    if (result.blob) {
      const url = URL.createObjectURL(result.blob);
      window.open(url, '_blank');
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-10">
      <FileUpload onFileUpload={handleFileUpload} isUploading={uploading} error={uploadError} />

      {validationResult && (
        <ValidationResults
          originalCount={validationResult.original_count!}
          filteredCount={validationResult.filtered_count!}
          invalidRecords={validationResult.invalid_records}
          onContinue={() => {}}
          onShowDetails={() => {
            alert("Detailed view coming soon!");
          }}
        />
      )}

      {validationResult?.filtered_count! > 0 && (
        <div className="space-y-2">
          <h2 className="text-xl font-semibold text-gray-800">Run Analysis</h2>
          <div className="flex flex-wrap gap-3">
            {['gc', 'nucleotide', 'enc', 'coa', 'rscu', 'pr2', 'neutrality'].map(type => (
              <button
                key={type}
                onClick={() => handleRunAnalysis(type)}
                className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition"
              >
                {type.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      )}

      {analysisResults.length > 0 && (
        <AnalysisResults
          results={analysisResults}
          onDownload={handleDownload}
          onView={handleView}
        />
      )}
    </div>
  );
}