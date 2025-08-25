const API_BASE_URL = 'http://localhost:5000';

export interface UploadResponse {
  success: boolean;
  message: string;
  filtered_path?: string;
  original_count?: number;
  filtered_count?: number;
  file_size?: string;
  invalid_records?: Array<{
    id: string;
    errors: string[];
  }>;
}

export interface AnalysisResponse {
  success: boolean;
  message: string;
  result_type: 'plot' | 'csv' | 'txt';
  download_url?: string;
  data?: any;
  blob?: Blob;
  filename?: string;
}

export class ApiService {
  static async uploadFasta(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${API_BASE_URL}/upload`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Upload failed: ${response.status} - ${errorText}`);
      }

      const result = await response.json();
      return result;
    } catch (error) {
      console.error('Upload error:', error);
      throw error;
    }
  }

  static async runAnalysis(analysisType: string): Promise<AnalysisResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/run-analysis?type=${analysisType}`, {
        method: 'GET',
        headers: {
          'Accept': '*/*',
        },
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Analysis failed: ${response.status} - ${errorText}`);
      }

      // Check if response is JSON or a file
      const contentType = response.headers.get('content-type');
      
      if (contentType && contentType.includes('application/json')) {
        const jsonResult = await response.json();
        return {
          success: true,
          message: 'Analysis completed',
          result_type: this.getResultType(analysisType),
          ...jsonResult
        };
      } else {
        // Handle file download (CSV, TXT, or image files)
        const blob = await response.blob();
        const filename = this.getFilenameFromResponse(response) || this.getDefaultFilename(analysisType);
        
        return {
          success: true,
          message: 'Analysis completed',
          result_type: this.getResultType(analysisType),
          blob,
          filename
        };
      }
    } catch (error) {
      console.error('Analysis error:', error);
      throw error;
    }
  }

  static async runGCAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/gc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async runNucleotideAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/nucleotide', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async runPR2Analysis(filteredPath: string): Promise<Blob> {
    const res = await fetch('http://localhost:5000/analyze/pr2', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    if (!res.ok) throw new Error('PR2 analysis failed');
    return await res.blob();
  }

  static async runENCAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/enc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async runNeutralityAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/neutrality', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async runCOAAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/coa', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async runRSCUAnalysis(filteredPath: string) {
    const res = await fetch('http://localhost:5000/analyze/rscu', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    return await res.json();
  }

  static async downloadCOAZip(filteredPath: string) {
    const res = await fetch('http://localhost:5000/download/coa_zip', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    if (!res.ok) throw new Error('Download failed');
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'COA_results.zip';
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  }

  static async downloadRSCUZip(filteredPath: string) {
    const res = await fetch('http://localhost:5000/download/rscu_zip', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filtered_path: filteredPath }),
    });
    if (!res.ok) throw new Error('Download failed');
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'RSCU_results.zip';
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  }

  private static getFilenameFromResponse(response: Response): string | null {
    const contentDisposition = response.headers.get('content-disposition');
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
      return filenameMatch ? filenameMatch[1].replace(/['"]/g, '') : null;
    }
    return null;
  }

  private static getDefaultFilename(analysisType: string): string {
    const extensions: Record<string, string> = {
      'gc': 'combined_summary.csv',
      'nucleotide': 'combined_summary.csv',
      'enc': 'enc_plot.png',
      'coa': 'coa_plot.png',
      'rscu': 'rscu_analysis.csv',
      'pr2': 'pr2_plot.png',
      'neutrality': 'neutrality_plot.png'
    };
    
    return extensions[analysisType] || `${analysisType}_analysis.csv`;
  }

  private static getResultType(analysisType: string): 'plot' | 'csv' | 'txt' {
    // Based on your backend, these analyses return plots (images)
    const plotTypes = ['enc', 'coa', 'pr2', 'neutrality'];
    // These return CSV/TXT data files
    const dataTypes = ['gc', 'nucleotide', 'rscu'];
    
    if (plotTypes.includes(analysisType)) {
      return 'plot';
    } else if (dataTypes.includes(analysisType)) {
      return 'csv';
    } else {
      return 'csv'; // default
    }
  }

  static downloadFile(blob: Blob, filename: string) {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  }

  // Helper method to check backend connectivity
  static async checkBackendStatus(): Promise<boolean> {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        method: 'GET',
        timeout: 5000
      } as any);
      return response.ok;
    } catch (error) {
      console.warn('Backend health check failed:', error);
      return false;
    }
  }
}