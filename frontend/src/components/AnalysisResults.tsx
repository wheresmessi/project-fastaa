import React from 'react';
import { Download, Eye, FileText, BarChart3 } from 'lucide-react';
import { ApiService } from '../services/api.ts';

interface AnalysisResult {
  id: string;
  name: string;
  status: 'completed' | 'running' | 'error';
  resultType: 'plot' | 'csv' | 'txt' | 'coa' | 'rscu';
  downloadUrl?: string;
  blob?: Blob;
  filename?: string;
  error?: string;
  tableData?: Record<string, any>;
  plotBlob?: Blob;
  plotFilename?: string;
  // COA-specific properties for multiple files
  plotBlobs?: Blob[];
  plotFilenames?: string[];
  coordsBlobs?: Blob[];
  coordsFilenames?: string[];
  codonBlob?: Blob;
  codonFilename?: string;
  // RSCU-specific properties
  rscuHighBlob?: Blob;
  rscuHighFilename?: string;
  deltaRscuBlob?: Blob;
  deltaRscuFilename?: string;
  summaryBlob?: Blob;
  summaryFilename?: string;
  species?: string;
  numGenes?: number;
  highFreqCodonsCount?: number;
  highFreqCodons?: string[];
  optimalCodonsCount?: number;
  optimalCodons?: string[];
}

interface AnalysisResultsProps {
  results: AnalysisResult[];
  onDownload: (result: AnalysisResult) => void;
  onView?: (result: AnalysisResult) => void;
}

export const AnalysisResults: React.FC<AnalysisResultsProps> = ({ 
  results, 
  onDownload, 
  onView 
}) => {
  const getIcon = (resultType: string) => {
    switch (resultType) {
      case 'plot':
        return BarChart3;
      case 'coa':
        return BarChart3;
      case 'rscu':
        return BarChart3;
      case 'csv':
      case 'txt':
        return FileText;
      default:
        return FileText;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-600 bg-green-100';
      case 'running':
        return 'text-blue-600 bg-blue-100';
      case 'error':
        return 'text-red-600 bg-red-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  };

  return (
    <div className="space-y-4">
      {results.map((result) => {
        const Icon = getIcon(result.resultType);
        const statusColor = getStatusColor(result.status);
        
        return (
          <div key={result.id} className="border border-gray-200 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${statusColor}`}>
                  {result.status === 'running' ? (
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-current"></div>
                  ) : (
                    <Icon className="w-5 h-5" />
                  )}
                </div>
                <div>
                  <h3 className="font-medium text-gray-900">{result.name}</h3>
                  <p className="text-sm text-gray-500">
                    {result.status === 'completed' && 'Analysis completed'}
                    {result.status === 'running' && 'Analysis in progress...'}
                    {result.status === 'error' && (result.error || 'Analysis failed')}
                  </p>
                </div>
              </div>
              
              {result.status === 'completed' && (
                <div className="flex items-center space-x-2">
                  {(result.resultType === 'plot' || result.resultType === 'coa' || result.resultType === 'rscu') && onView && (
                    <button
                      onClick={() => onView(result)}
                      className="flex items-center space-x-1 text-blue-600 hover:text-blue-700 font-medium text-sm px-3 py-1 rounded-md hover:bg-blue-50 transition-colors"
                    >
                      <Eye className="w-4 h-4" />
                      <span>View</span>
                    </button>
                  )}
                  <button
                    onClick={() => onDownload(result)}
                    className="flex items-center space-x-1 text-green-600 hover:text-green-700 font-medium text-sm px-3 py-1 rounded-md hover:bg-green-50 transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    <span>Download</span>
                  </button>
                </div>
              )}
            </div>

            {result.status === 'completed' && (result.id === 'gc' || result.id === 'nucleotide') && result.tableData && (
              <div className="mt-4 overflow-x-auto">
                <table className="min-w-max table-auto border border-gray-200 rounded">
                  <thead>
                    <tr>
                      {Object.keys(result.tableData).map((key) => (
                        <th key={key} className="px-3 py-2 border-b text-xs font-semibold text-gray-700 bg-gray-50">{key}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      {Object.values(result.tableData).map((val, i) => (
                        <td key={i} className="px-3 py-2 border-b text-sm text-gray-900">{val}</td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>
            )}

            {/* COA-specific display for multiple plots */}
            {result.status === 'completed' && result.resultType === 'coa' && result.plotBlobs && result.plotFilenames && (
              <div className="mt-4">
                <h4 className="text-sm font-medium text-gray-700 mb-2">COA Analysis Results:</h4>
                <div className="space-y-2">
                  {result.plotFilenames.map((filename, index) => (
                    <div key={index} className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{filename}</span>
                      <div className="flex space-x-1">
                        <button
                          onClick={() => {
                            const url = URL.createObjectURL(result.plotBlobs![index]);
                            window.open(url, '_blank');
                            URL.revokeObjectURL(url);
                          }}
                          className="text-blue-600 hover:text-blue-700 text-xs px-2 py-1 rounded hover:bg-blue-50"
                        >
                          View
                        </button>
                        <button
                          onClick={() => ApiService.downloadFile(result.plotBlobs![index], filename)}
                          className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                        >
                          Download
                        </button>
                      </div>
                    </div>
                  ))}
                  {result.coordsFilenames && result.coordsBlobs && result.coordsFilenames.map((filename, index) => (
                    <div key={`coords-${index}`} className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{filename}</span>
                      <button
                        onClick={() => ApiService.downloadFile(result.coordsBlobs![index], filename)}
                        className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                      >
                        Download CSV
                      </button>
                    </div>
                  ))}
                  {result.codonBlob && result.codonFilename && (
                    <div className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{result.codonFilename}</span>
                      <button
                        onClick={() => ApiService.downloadFile(result.codonBlob!, result.codonFilename!)}
                        className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                      >
                        Download Matrix
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* RSCU-specific display for multiple files */}
            {result.status === 'completed' && result.resultType === 'rscu' && (
              <div className="mt-4">
                <h4 className="text-sm font-medium text-gray-700 mb-2">RSCU Analysis Results:</h4>
                <div className="space-y-2">
                  {/* Analysis Summary */}
                  {result.species && (
                    <div className="bg-blue-50 p-3 rounded-lg">
                      <div className="grid grid-cols-2 gap-2 text-sm">
                        <div><span className="font-medium">Species:</span> {result.species}</div>
                        <div><span className="font-medium">Number of Genes:</span> {result.numGenes || 'N/A'}</div>
                        <div><span className="font-medium">High Frequency Codons:</span> {result.highFreqCodonsCount || 0}</div>
                        <div><span className="font-medium">Optimal Codons:</span> {result.optimalCodonsCount || 0}</div>
                      </div>
                      {result.highFreqCodons && result.highFreqCodons.length > 0 && (
                        <div className="mt-2">
                          <span className="font-medium text-xs">High Frequency Codons:</span>
                          <div className="text-xs text-gray-600 mt-1">{result.highFreqCodons.join(', ')}</div>
                        </div>
                      )}
                      {result.optimalCodons && result.optimalCodons.length > 0 && (
                        <div className="mt-2">
                          <span className="font-medium text-xs">Optimal Codons:</span>
                          <div className="text-xs text-gray-600 mt-1">{result.optimalCodons.join(', ')}</div>
                        </div>
                      )}
                    </div>
                  )}
                  
                  {/* RSCU High file */}
                  {result.rscuHighBlob && result.rscuHighFilename && (
                    <div className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{result.rscuHighFilename}</span>
                      <button
                        onClick={() => ApiService.downloadFile(result.rscuHighBlob!, result.rscuHighFilename!)}
                        className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                      >
                        Download
                      </button>
                    </div>
                  )}
                  
                  {/* Delta RSCU file */}
                  {result.deltaRscuBlob && result.deltaRscuFilename && (
                    <div className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{result.deltaRscuFilename}</span>
                      <button
                        onClick={() => ApiService.downloadFile(result.deltaRscuBlob!, result.deltaRscuFilename!)}
                        className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                      >
                        Download
                      </button>
                    </div>
                  )}
                  
                  {/* Summary file */}
                  {result.summaryBlob && result.summaryFilename && (
                    <div className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <span className="text-sm text-gray-600">{result.summaryFilename}</span>
                      <button
                        onClick={() => ApiService.downloadFile(result.summaryBlob!, result.summaryFilename!)}
                        className="text-green-600 hover:text-green-700 text-xs px-2 py-1 rounded hover:bg-green-50"
                      >
                        Download
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}

            {result.plotBlob && result.plotFilename && result.resultType !== 'coa' && result.resultType !== 'rscu' && (
              <div className="mt-4 flex space-x-2">
                <button
                  onClick={() => onView && onView(result)}
                  className="flex items-center space-x-1 text-blue-600 hover:text-blue-700 font-medium text-sm px-3 py-1 rounded-md hover:bg-blue-50 transition-colors"
                >
                  <Eye className="w-4 h-4" />
                  <span>View</span>
                </button>
                <button 
                  onClick={() => ApiService.downloadFile(result.plotBlob as Blob, result.plotFilename as string)} 
                  className="flex items-center space-x-1 text-green-600 hover:text-green-700 font-medium text-sm px-3 py-1 rounded-md hover:bg-green-50 transition-colors"
                >
                  <Download className="w-4 h-4" />
                  <span>Download ENC–GC3s Plot</span>
                </button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};