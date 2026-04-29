export const getProfilePicture = async (userId: string) => {
    try {
        const response = await fetch(
            `/api/profile-picture/get-picture-url?user_id=${userId}`,
            {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            }
        );

        if (response.ok) {
            const data = await response.json();
            return data.url;
        } else {
            console.error('Failed to get profile picture URL');
            return null;
        }
    } catch (error) {
        console.error('Error fetching profile picture:', error);
        return null;
    }
};
