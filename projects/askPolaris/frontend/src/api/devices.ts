export interface BackendDevice {
    deviceId: number;
    category: string;
    displayName: string;
    displayOrder: number;
}

export interface UserDevice {
    userInventoryId: number;
    deviceId: number;
    category: string;
    displayName: string;
    serialNumber: string;
    assignedDate: string;
    notes: string;
}

export interface UserDevicesResponse {
    UserID: string;
    devices: UserDevice[];
    accessories: UserDevice[];
}

export const getDeviceOptions = async (): Promise<BackendDevice[]> => {
    try {
        const response = await fetch('/api/device-options', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (response.ok) {
            const data = await response.json();
            return data;
        } else {
            console.error('Failed to fetch device options');
            return [];
        }
    } catch (error) {
        console.error('Error fetching device options:', error);
        return [];
    }
};

export const getUserDevices = async (
    userId: string
): Promise<UserDevicesResponse | null> => {
    try {
        const response = await fetch(`/api/device-options/user/${userId}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (response.ok) {
            const data = await response.json();
            return data;
        } else {
            console.error('Failed to fetch user devices');
            return null;
        }
    } catch (error) {
        console.error('Error fetching user devices:', error);
        return null;
    }
};

export const assignDevicesToUser = async (
    userId: string,
    devices: Array<{
        deviceId: number;
        serialNumber?: string;
        notes?: string;
    }>
): Promise<boolean> => {
    try {
        const response = await fetch('/api/device-options/assign', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                UserID: userId,
                devices: devices,
            }),
        });

        return response.ok;
    } catch (error) {
        console.error('Error assigning devices to user:', error);
        return false;
    }
};
