import React, { useState, useRef, useEffect } from 'react';
import ReactCrop, { type Crop, centerCrop, makeAspectCrop } from 'react-image-crop';
import 'react-image-crop/dist/ReactCrop.css';
import './UploadPhotoModal.css';

interface UploadPhotoModalProps {
  onClose: () => void;
  onUpload: (blob: Blob) => void;
}

// Helper function to generate a Blob for the cropped image
async function getCroppedBlob(image: HTMLImageElement, crop: Crop): Promise<Blob> {
  console.log('getCroppedBlob called with image:', image.width, 'x', image.height, ' Crop:', crop);
  if (!crop.width || !crop.height) {
    return Promise.reject(new Error('Crop width or height is zero.'));
  }

  const canvas = document.createElement('canvas');
  
  // Convert crop from percentage to pixels if necessary
  const cropPx = {
    x: crop.unit === '%' ? (crop.x / 100) * image.width : crop.x,
    y: crop.unit === '%' ? (crop.y / 100) * image.height : crop.y,
    width: crop.unit === '%' ? (crop.width / 100) * image.width : crop.width,
    height: crop.unit === '%' ? (crop.height / 100) * image.height : crop.height,
  };

  console.log('Calculated crop in pixels:', cropPx);

  if (!cropPx.width || !cropPx.height) {
    return Promise.reject(new Error('Calculated pixel crop width or height is zero.'));
  }

  const scaleX = image.naturalWidth / image.width;
  const scaleY = image.naturalHeight / image.height;

  const pixelRatio = window.devicePixelRatio || 1;
  canvas.width = Math.floor(cropPx.width * pixelRatio);
  canvas.height = Math.floor(cropPx.height * pixelRatio);
  console.log('Canvas dimensions (with pixelRatio):', canvas.width, 'x', canvas.height);

  const ctx = canvas.getContext('2d');
  if (!ctx) {
    return Promise.reject(new Error('Failed to get canvas context'));
  }
  ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  ctx.imageSmoothingQuality = 'high';

  ctx.drawImage(
    image,
    cropPx.x * scaleX, // Source X from natural image
    cropPx.y * scaleY, // Source Y from natural image
    cropPx.width * scaleX, // Source Width from natural image
    cropPx.height * scaleY, // Source Height from natural image
    0, // Destination X on canvas
    0, // Destination Y on canvas
    cropPx.width, // Destination width on canvas (before pixelRatio scaling of context)
    cropPx.height // Destination height on canvas
  );

  // Apply circular mask
  ctx.globalCompositeOperation = 'destination-in';
  ctx.beginPath();
  // Assuming cropPx.width and cropPx.height define the bounding box of the circle
  // The ellipse will be centered in this box.
  ctx.ellipse(cropPx.width / 2, cropPx.height / 2, cropPx.width / 2, cropPx.height / 2, 0, 0, 2 * Math.PI);
  ctx.fill();
  ctx.globalCompositeOperation = 'source-over'; // Reset composite operation

  // Log a small portion of canvas data to check if it's blank
  try {
    const imageData = ctx.getImageData(0, 0, Math.min(5, canvas.width / pixelRatio), Math.min(5, canvas.height / pixelRatio));
    console.log('Sample canvas imageData (first few pixels):', imageData.data.slice(0, 20));
  } catch (e) {
    console.warn('Could not get sample imageData from canvas', e);
  }

  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        console.error('canvas.toBlob() resulted in null. Canvas might be blank or too small.');
        reject(new Error('Canvas toBlob resulted in null blob.'));
        return;
      }
      console.log('Generated blob in getCroppedBlob - size:', blob.size, 'type:', blob.type);
      resolve(blob);
    }, 'image/png');
  });
}

const UploadPhotoModal: React.FC<UploadPhotoModalProps> = ({ onClose, onUpload }) => {
  const [selectedSrc, setSelectedSrc] = useState<string | null>(null);
  const [originalFile, setOriginalFile] = useState<File | null>(null);
  const [crop, setCrop] = useState<Crop>();
  const [isUploading, setIsUploadingInternal] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadSuccess, setUploadSuccessInternal] = useState(false);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const uploadIntervalRef = useRef<number | null>(null);
  const aspect = 1;

  // Wrapped state setters with logging
  const setIsUploading = (val: boolean) => {
    console.log('[UploadPhotoModal] setIsUploading to:', val);
    setIsUploadingInternal(val);
  };
  const setUploadSuccess = (val: boolean) => {
    console.log('[UploadPhotoModal] setUploadSuccess to:', val);
    setUploadSuccessInternal(val);
  };

  const onImageLoad = (e: React.SyntheticEvent<HTMLImageElement>) => {
    const { width, height } = e.currentTarget;
    console.log('onImageLoad - displayed image w:', width, 'h:', height);
    const newCrop = centerCrop(
      makeAspectCrop({ unit: '%', width: 90 }, aspect, width, height),
      width,
      height
    );
    console.log('onImageLoad - initial crop set:', newCrop);
    setCrop(newCrop);
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files && event.target.files.length > 0) {
      const file = event.target.files[0];
      setOriginalFile(file);
      setCrop(undefined); // Reset crop
      setSelectedSrc(null); // Clear previous src before new one loads to ensure onImageLoad fires
      setIsUploading(false); // Ensure this is false
      setUploadProgress(0);
      setUploadSuccess(false); // Ensure this is false
      const reader = new FileReader();
      reader.addEventListener('load', () => setSelectedSrc(reader.result as string));
      reader.readAsDataURL(file);
      // Reset file input value to allow selecting the same file again
      event.target.value = '';
    } else {
        setSelectedSrc(null);
        setOriginalFile(null);
    }
  };

  const handleRemoveFile = () => {
    setSelectedSrc(null);
    setOriginalFile(null);
    setCrop(undefined);
    setIsUploading(false); // Ensure this is false
    setUploadProgress(0);
    setUploadSuccess(false); // Ensure this is false
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleUploadClick = async () => {
    if (imgRef.current && crop && crop.width && crop.height && originalFile) {
      setIsUploading(true);
      setUploadProgress(0);
      setUploadSuccess(false);
      try {
        const croppedBlob = await getCroppedBlob(imgRef.current, crop);
        
        // Simulate upload progress
        let progress = 0;
        // Clear any existing interval before starting a new one
        if (uploadIntervalRef.current) {
          clearInterval(uploadIntervalRef.current);
        }
        uploadIntervalRef.current = window.setInterval(() => {
          progress += 10;
          if (progress <= 100) {
            setUploadProgress(progress);
          } else {
            if (uploadIntervalRef.current) clearInterval(uploadIntervalRef.current);
            uploadIntervalRef.current = null;
            setIsUploading(false);
            setUploadSuccess(true);
            onUpload(croppedBlob);
          }
        }, 200); // Adjust interval timing as needed

      } catch (error) {
        console.error('Error cropping/uploading image:', error);
        setIsUploading(false);
        // Optionally, display an error to the user within the modal
      }
    } else {
      console.warn('Upload clicked without valid image, crop, or original file.');
    }
  };

  const handleBrowseClick = () => {
    fileInputRef.current?.click();
  }

  // Effect to clean up if component unmounts during upload
  useEffect(() => {
    // Return a cleanup function
    return () => {
      if (uploadIntervalRef.current) {
        console.log('[UploadPhotoModal] Cleanup: Clearing upload interval on unmount or isUploading change');
        clearInterval(uploadIntervalRef.current);
        uploadIntervalRef.current = null;
      }
    };
  }, []); // Empty dependency array: runs only on mount and unmount

  const handleCancelButtonClick = () => {
    if (isUploading) {
      console.log('[UploadPhotoModal] Cancel button clicked during upload. Stopping upload.');
      if (uploadIntervalRef.current) {
        clearInterval(uploadIntervalRef.current);
        uploadIntervalRef.current = null;
      }
      setIsUploading(false);
      setUploadProgress(0);
      // Note: uploadSuccess remains false. User is returned to crop/selection view.
    } else {
      console.log('[UploadPhotoModal] Cancel button clicked (not uploading). Closing modal.');
      onClose(); // Call the original onClose to close the modal
    }
  };

  if (uploadSuccess) {
    return (
      <div className="modal-overlay">
        <div className="modal-content">
          <h2>Upload Profile Photo</h2>
          <p className="upload-success-message">Profile photo successfully uploaded!</p>
          <div className="modal-actions">
            <button type="button" className="btn btn-primary upload-btn-modal" onClick={onClose}>
              Close
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="modal-overlay" onClick={!isUploading ? onClose : undefined}> 
      <div className="modal-content" onClick={(e) => e.stopPropagation()}> 
        <h2>Upload Profile Photo</h2>
        
        {!selectedSrc && !isUploading && !uploadSuccess && (
          <>
            <p className="modal-recommendation">
                Recommended photo size 250 x 250 px, 1MB max, jpg, png, or gif
            </p>
            <div className="file-input-area">
              <button type="button" className="btn-browse-file" onClick={handleBrowseClick}>
                Browse File
              </button>
            </div>
          </>
        )}

        {selectedSrc && !uploadSuccess && (
          <>
            {originalFile && (
              <div className="file-input-area-selected"> 
                  <div className="file-info-and-remove">
                    <div className="file-info">
                        <button type="button" className="btn-browse-file-small" onClick={handleBrowseClick}>
                            Browse File
                        </button>
                        <span className="selected-file-name-text" title={originalFile.name}>{originalFile.name}</span>
                    </div>
                    <button type="button" className="btn-remove-file" onClick={handleRemoveFile} aria-label="Remove file">
                        &times;
                    </button>
                  </div>
                  {isUploading && (
                    <div className="progress-bar-container-inline">
                      <div className="progress-bar-fill-inline" style={{ width: `${uploadProgress}%` }}></div>
                    </div>
                  )}
              </div>
            )}
            {!isUploading && (
                <div className="crop-container" style={{ marginBottom: '1.5rem' }}>
                <ReactCrop
                    crop={crop}
                    onChange={(_, percentCrop) => setCrop(percentCrop)}
                    circularCrop
                    keepSelection
                    aspect={aspect}
                    minWidth={100}
                >
                    <img 
                    ref={imgRef} 
                    src={selectedSrc} 
                    alt="Crop preview" 
                    onLoad={onImageLoad} 
                    style={{ maxHeight: '400px', objectFit: 'contain' }} 
                    />
                </ReactCrop>
                </div>
            )}
          </>
        )}
        
        {/* Hidden file input - always present to allow re-selection */} 
        <input 
            type="file" 
            ref={fileInputRef} 
            style={{ display: 'none' }} 
            accept="image/jpeg, image/png, image/gif"
            onChange={handleFileChange}
        />

        <div className="modal-actions">
          {!isUploading && selectedSrc && !uploadSuccess && (
            <button 
              type="button" 
              className="btn btn-primary upload-btn-modal" 
              onClick={handleUploadClick} 
              disabled={!crop?.width}
            >
              Crop & Upload
            </button>
          )}
          {isUploading && !uploadSuccess && (
             <button 
              type="button" 
              className="btn btn-primary upload-btn-modal" 
              disabled={true} 
            >
              {`Uploading Photo (${uploadProgress}%)`}
            </button>
          )}
          {!uploadSuccess && (
            <button type="button" className="btn btn-secondary cancel-btn-modal" onClick={handleCancelButtonClick} disabled={isUploading && uploadProgress === 100}>
              Cancel
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default UploadPhotoModal; 