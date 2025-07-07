export interface UploadResponse {
  success: boolean;
  message: string;
  filtered_path?: string;
  original_count?: number;
  filtered_count?: number;
  file_size?: string;
}

export interface AnalysisResponse {
  success: boolean;
  message: string;
  result_type: 'plot' | 'csv' | 'txt';
  download_url?: string;
  data?: any;
}

export type AnalysisType = 'gc' | 'nucleotide' | 'enc' | 'coa' | 'rscu' | 'pr2' | 'neutrality';