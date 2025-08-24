import React, { useCallback, useState } from 'react';
import { Upload, AlertCircle } from 'lucide-react';

interface FileUploadProps {
  onFileUpload: (file: File) => void;
  isUploading: boolean;
  error?: string;
}

export const FileUpload: React.FC<FileUploadProps> = ({ onFileUpload, isUploading, error }) => {
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (file.name.toLowerCase().endsWith('.fasta') || file.name.toLowerCase().endsWith('.fa') || file.name.toLowerCase().endsWith('.txt')) {
        onFileUpload(file);
      }
    }
  }, [onFileUpload]);

  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      onFileUpload(e.target.files[0]);
    }
  }, [onFileUpload]);

  return (
    <div className="text-center">
      <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
        <Upload className="w-8 h-8 text-green-600" />
      </div>
      <h2 className="text-xl font-semibold text-gray-900 mb-2">Upload FASTA/TXT File</h2>
      <p className="text-gray-500 mb-8">Select your FASTA or TXT file containing coding sequences</p>
      
      <div
        className={`border-2 border-dashed rounded-lg p-12 mb-6 transition-colors ${
          dragActive 
            ? 'border-green-400 bg-green-50' 
            : error 
            ? 'border-red-300 bg-red-50' 
            : 'border-gray-300 hover:border-green-400'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          type="file"
          id="file-upload"
          className="hidden"
          accept=".fasta,.fa,.txt"
          onChange={handleChange}
          disabled={isUploading}
        />
        <label htmlFor="file-upload" className="cursor-pointer">
          {isUploading ? (
            <div className="flex flex-col items-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mb-4"></div>
              <p className="text-gray-600">Processing your file...</p>
            </div>
          ) : (
            <div className="flex flex-col items-center">
              <Upload className="w-12 h-12 text-gray-400 mb-4" />
              <p className="text-gray-600">Drag & drop your FASTA/TXT file here</p>
              <p className="text-sm text-gray-400 mt-2">or click to browse</p>
              <p className="text-xs text-gray-400 mt-2">Supported formats: .fasta, .fa, .txt</p>
            </div>
          )}
        </label>
      </div>
      
      {error && (
        <div className="flex items-center justify-center space-x-2 text-red-600 mb-4">
          <AlertCircle className="w-4 h-4" />
          <span className="text-sm">{error}</span>
        </div>
      )}
    </div>
  );
};