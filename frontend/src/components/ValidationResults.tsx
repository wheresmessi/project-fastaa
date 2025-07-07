import React from 'react';
import { AlertCircle, CheckCircle, FileText, AlertTriangle } from 'lucide-react';

interface InvalidRecord {
  id: string;
  errors: string[];
}

interface ValidationResultsProps {
  originalCount: number;
  filteredCount: number;
  invalidRecords?: InvalidRecord[];
  onContinue: () => void;
  onShowDetails: () => void;
}

// Helper function to analyze common errors
const getCommonErrors = (invalidRecords: InvalidRecord[]) => {
  const errorCounts: Record<string, number> = {};
  
  invalidRecords.forEach(record => {
    record.errors.forEach(error => {
      errorCounts[error] = (errorCounts[error] || 0) + 1;
    });
  });

  return Object.entries(errorCounts)
    .map(([type, count]) => ({ type, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 5); // Show top 5 most common errors
};

export const ValidationResults: React.FC<ValidationResultsProps> = ({
  originalCount,
  filteredCount,
  invalidRecords = [],
  onContinue,
  onShowDetails
}) => {
  const validationRate = originalCount > 0 ? (filteredCount / originalCount * 100) : 0;
  const hasInvalidRecords = invalidRecords.length > 0;

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-center space-x-3">
            <FileText className="w-8 h-8 text-blue-600" />
            <div>
              <p className="text-sm text-blue-600 font-medium">Total Sequences</p>
              <p className="text-2xl font-bold text-blue-900">{originalCount}</p>
            </div>
          </div>
        </div>

        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <div className="flex items-center space-x-3">
            <CheckCircle className="w-8 h-8 text-green-600" />
            <div>
              <p className="text-sm text-green-600 font-medium">Valid CDS</p>
              <p className="text-2xl font-bold text-green-900">{filteredCount}</p>
            </div>
          </div>
        </div>

        <div className={`${hasInvalidRecords ? 'bg-amber-50 border-amber-200' : 'bg-gray-50 border-gray-200'} border rounded-lg p-4`}>
          <div className="flex items-center space-x-3">
            {hasInvalidRecords ? (
              <AlertTriangle className="w-8 h-8 text-amber-600" />
            ) : (
              <AlertCircle className="w-8 h-8 text-gray-400" />
            )}
            <div>
              <p className={`text-sm font-medium ${hasInvalidRecords ? 'text-amber-600' : 'text-gray-500'}`}>
                Invalid Sequences
              </p>
              <p className={`text-2xl font-bold ${hasInvalidRecords ? 'text-amber-900' : 'text-gray-700'}`}>
                {originalCount - filteredCount}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Validation Rate */}
      <div className="bg-white border border-gray-200 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Validation Summary</h3>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            validationRate >= 80 ? 'bg-green-100 text-green-800' :
            validationRate >= 60 ? 'bg-yellow-100 text-yellow-800' :
            'bg-red-100 text-red-800'
          }`}>
            {validationRate.toFixed(1)}% Valid
          </span>
        </div>
        
        <div className="w-full bg-gray-200 rounded-full h-3 mb-4">
          <div 
            className={`h-3 rounded-full transition-all duration-500 ${
              validationRate >= 80 ? 'bg-green-500' :
              validationRate >= 60 ? 'bg-yellow-500' :
              'bg-red-500'
            }`}
            style={{ width: `${validationRate}%` }}
          ></div>
        </div>

        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-gray-600">Sequences processed:</span>
            <span className="font-medium text-gray-900 ml-2">{originalCount}</span>
          </div>
          <div>
            <span className="text-gray-600">Valid CDS found:</span>
            <span className="font-medium text-green-600 ml-2">{filteredCount}</span>
          </div>
        </div>
      </div>

      {/* Common Validation Issues */}
      {hasInvalidRecords && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-6">
          <h4 className="font-medium text-amber-900 mb-3 flex items-center">
            <AlertTriangle className="w-5 h-5 mr-2" />
            Common Validation Issues Found
          </h4>
          <div className="space-y-2 text-sm">
            {getCommonErrors(invalidRecords).map((error, index) => (
              <div key={index} className="flex items-center justify-between">
                <span className="text-amber-800">{error.type}</span>
                <span className="bg-amber-200 text-amber-900 px-2 py-1 rounded text-xs font-medium">
                  {error.count} sequences
                </span>
              </div>
            ))}
          </div>
          
          <button
            onClick={onShowDetails}
            className="mt-4 text-amber-700 hover:text-amber-800 text-sm font-medium underline"
          >
            View detailed validation report
          </button>
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex items-center justify-center space-x-4">
        <button
          onClick={onContinue}
          disabled={filteredCount === 0}
          className="bg-green-600 text-white px-8 py-3 rounded-lg font-medium hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Continue with {filteredCount} Valid Sequences
        </button>
      </div>
    </div>
  );
};