export const getProfilePictureUrl = async (
    userId: string
): Promise<string | null> => {
    try {
        const response = await fetch(
            `/api/profile-picture/get-picture-url?user_id=${userId}`
        );
        if (!response.ok) {
            return null;
        }
        const data = await response.json();
        return data.url;
    } catch (error) {
        console.error('Error fetching profile picture URL:', error);
        return null;
    }
};

export const uploadProfilePicture = async (userId: string, imageFile: File) => {
    const formData = new FormData();
    formData.append('user_id', userId);
    formData.append('image', imageFile);

    const response = await fetch('/api/profile-picture/upload', {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        throw new Error('Failed to upload profile picture');
    }

    return response.json();
};
