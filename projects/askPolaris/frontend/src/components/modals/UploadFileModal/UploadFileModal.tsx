import { useState } from "react";

const [showUploadModal, setShowUploadModal] = useState(false);
const [uploadFile, setUploadFile] = useState<File | null>(null);
const [uploading, setUploading] = useState(false);
const [uploaded, setUploaded] = useState(false);

const handleFileUpload = () => {
    if (!uploadFile) return;
    setUploading(true);
    setTimeout(() => {
        setUploading(false);
        setUploaded(true);
    }, 2000);
};

const resetUploadModal = () => {
    setShowUploadModal(false);
    setUploadFile(null);
    setUploading(false);
    setUploaded(false);
};
