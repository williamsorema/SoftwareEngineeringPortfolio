export const getUserProfile = async (userId: string) => {
    try {
        const response = await fetch(`http://localhost:5001/api/auth/${userId}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        return data;
    } catch (error) {
        console.error("Error fetching user profile:", error);
        throw error;
    }
};
