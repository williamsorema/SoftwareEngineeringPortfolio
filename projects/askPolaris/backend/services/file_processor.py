import os
import logging
from typing import Dict, Optional
import tempfile

class FileProcessor:
    """
    Service to extract text content from uploaded files for immediate analysis
    """
    
    @staticmethod
    def extract_text_content(file, filename: str) -> Optional[str]:
        """
        Extract text content from an uploaded file
        
        Args:
            file: Flask file object
            filename: Name of the file
            
        Returns:
            Extracted text content or None if extraction fails
        """
        try:
            # Reset file pointer to beginning
            file.seek(0)
            
            # Get file extension
            _, ext = os.path.splitext(filename.lower())
            
            if ext in ['.txt', '.log', '.cfg', '.conf', '.ini', '.csv']:
                # Plain text files
                return FileProcessor._extract_plain_text(file)
            elif ext in ['.json']:
                # JSON files
                return FileProcessor._extract_json_content(file)
            elif ext in ['.py', '.js', '.html', '.css', '.xml', '.yaml', '.yml']:
                # Code/markup files
                return FileProcessor._extract_plain_text(file)
            elif ext == '.pdf':
                # PDF files
                return FileProcessor._extract_pdf_content(file, filename)
            elif ext in ['.docx', '.doc']:
                # Word documents
                return FileProcessor._extract_docx_content(file, filename)
            elif ext in ['.xlsx', '.xls']:
                # Excel files
                return FileProcessor._extract_excel_content(file, filename)
            else:
                # Try to read as text anyway (many files are readable as text)
                try:
                    return FileProcessor._extract_plain_text(file)
                except:
                    logging.warning(f"Could not extract text from {filename} (extension: {ext})")
                    return f"[File uploaded: {filename}. Content extraction not supported for this file type, but file has been saved for future analysis.]"
        
        except Exception as e:
            logging.error(f"Error extracting content from {filename}: {e}")
            return f"[File uploaded: {filename}. Error reading content: {str(e)}]"
    
    @staticmethod
    def _extract_plain_text(file) -> str:
        """Extract plain text content"""
        try:
            # Try UTF-8 first
            content = file.read().decode('utf-8')
        except UnicodeDecodeError:
            # Fallback to latin-1 if UTF-8 fails
            file.seek(0)
            content = file.read().decode('latin-1', errors='ignore')
        
        # Limit content size (prevent huge files from overwhelming the prompt)
        max_chars = 10000  # 10k characters max
        if len(content) > max_chars:
            content = content[:max_chars] + f"\n\n[Content truncated - file is {len(content)} characters total]"
        
        return content
    
    @staticmethod
    def _extract_json_content(file) -> str:
        """Extract and format JSON content"""
        try:
            import json as json_lib
            file.seek(0)
            content = file.read().decode('utf-8')
            # Try to parse and pretty-print JSON
            parsed = json_lib.loads(content)
            formatted = json_lib.dumps(parsed, indent=2)
            
            # Limit size
            max_chars = 8000
            if len(formatted) > max_chars:
                formatted = formatted[:max_chars] + f"\n\n[JSON content truncated]"
            
            return formatted
        except:
            # If JSON parsing fails, treat as plain text
            return FileProcessor._extract_plain_text(file)
    
    @staticmethod
    def _extract_pdf_content(file, filename: str) -> str:
        """Extract text content from PDF files"""
        try:
            import PyPDF2
            file.seek(0)
            
            # Create PDF reader
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Extract text from all pages
            text_content = []
            max_pages = min(len(pdf_reader.pages), 10)  # Limit to first 10 pages
            
            for page_num in range(max_pages):
                page = pdf_reader.pages[page_num]
                text_content.append(f"--- Page {page_num + 1} ---")
                text_content.append(page.extract_text())
            
            content = "\n".join(text_content)
            
            # Limit total content size
            max_chars = 12000
            if len(content) > max_chars:
                content = content[:max_chars] + f"\n\n[PDF content truncated - {len(pdf_reader.pages)} total pages]"
            
            return content if content.strip() else f"[PDF file: {filename}. No readable text found - may be image-based PDF]"
            
        except ImportError:
            logging.warning("PyPDF2 not installed. Install with: pip install PyPDF2")
            return f"[PDF file uploaded: {filename}. PDF processing requires PyPDF2 library. File saved for background processing.]"
        except Exception as e:
            logging.error(f"Error extracting PDF content: {e}")
            return f"[PDF file: {filename}. Error extracting content: {str(e)}. File saved for background processing.]"
    
    @staticmethod
    def _extract_docx_content(file, filename: str) -> str:
        """Extract text content from DOCX files"""
        try:
            from docx import Document
            file.seek(0)
            
            # Create document object
            doc = Document(file)
            
            # Extract text from paragraphs
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(" | ".join(row_text))
            
            content = "\n".join(text_content)
            
            # Limit content size
            max_chars = 12000
            if len(content) > max_chars:
                content = content[:max_chars] + f"\n\n[DOCX content truncated]"
            
            return content if content.strip() else f"[DOCX file: {filename}. No readable text found]"
            
        except ImportError:
            logging.warning("python-docx not installed. Install with: pip install python-docx")
            return f"[DOCX file uploaded: {filename}. DOCX processing requires python-docx library. File saved for background processing.]"
        except Exception as e:
            logging.error(f"Error extracting DOCX content: {e}")
            return f"[DOCX file: {filename}. Error extracting content: {str(e)}. File saved for background processing.]"
    
    @staticmethod
    def _extract_excel_content(file, filename: str) -> str:
        """Extract text content from Excel files"""
        try:
            import pandas as pd
            file.seek(0)
            
            # Read Excel file
            excel_data = pd.read_excel(file, sheet_name=None)  # Read all sheets
            
            text_content = []
            
            for sheet_name, df in excel_data.items():
                text_content.append(f"--- Sheet: {sheet_name} ---")
                
                # Convert DataFrame to string representation
                # Limit rows to prevent huge output
                max_rows = 50
                if len(df) > max_rows:
                    df_sample = df.head(max_rows)
                    text_content.append(df_sample.to_string(index=False))
                    text_content.append(f"[Showing first {max_rows} rows of {len(df)} total rows]")
                else:
                    text_content.append(df.to_string(index=False))
            
            content = "\n".join(text_content)
            
            # Limit total content size
            max_chars = 12000
            if len(content) > max_chars:
                content = content[:max_chars] + f"\n\n[Excel content truncated]"
            
            return content
            
        except ImportError:
            logging.warning("pandas not installed. Install with: pip install pandas openpyxl")
            return f"[Excel file uploaded: {filename}. Excel processing requires pandas and openpyxl libraries. File saved for background processing.]"
        except Exception as e:
            logging.error(f"Error extracting Excel content: {e}")
            return f"[Excel file: {filename}. Error extracting content: {str(e)}. File saved for background processing.]"
    
    @staticmethod
    def get_file_summary(filename: str, content: str) -> str:
        """
        Generate a brief summary of the file for logging/display
        """
        lines = content.split('\n')
        return f"File: {filename} ({len(content)} chars, {len(lines)} lines)"

# Create singleton instance
file_processor = FileProcessor() 