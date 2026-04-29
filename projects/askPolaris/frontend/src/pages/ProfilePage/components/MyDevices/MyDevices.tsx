import './MyDevices.css';
import { useState, useEffect } from 'react';
import { useAuth } from '../../../../context/AuthContext';
import { getUserDevices } from '../../../../api/devices';
import {
    mapUserDevicesToFrontend,
    getDeviceImagePath,
} from '../../../../data/devices';
import type { Device } from '../../../../data/devices';
import checkmark from '../../../../assets/images/chat/bubbles/check_circle.svg';

function MyDevices() {
    const { user } = useAuth();
    const [userDevices, setUserDevices] = useState<Device[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const loadUserDevices = async () => {
            if (!user?.UserID) {
                setLoading(false);
                return;
            }

            try {
                setLoading(true);
                setError(null);

                const userDevicesResponse = await getUserDevices(user.UserID);

                if (userDevicesResponse) {
                    // Combine devices and accessories
                    const allUserDevices = [
                        ...userDevicesResponse.devices,
                        ...userDevicesResponse.accessories,
                    ];

                    // Map to frontend format with images
                    const mappedDevices =
                        mapUserDevicesToFrontend(allUserDevices);
                    setUserDevices(mappedDevices);
                } else {
                    setUserDevices([]);
                }
            } catch (error) {
                console.error('Error loading user devices:', error);
                setError('Failed to load devices');
                setUserDevices([]);
            } finally {
                setLoading(false);
            }
        };

        loadUserDevices();
    }, [user?.UserID]);

    // Loading state
    if (loading) {
        return (
            <div className="mip-my-devices">
                <h3 className="title-large">My Devices</h3>
                <div className="mip-devices-grid">
                    <p className="body-medium">Loading your devices...</p>
                </div>
            </div>
        );
    }

    // Error state
    if (error) {
        return (
            <div className="mip-my-devices">
                <h3 className="title-large">My Devices</h3>
                <div className="mip-devices-grid">
                    <p className="body-medium" style={{ color: 'red' }}>
                        {error}. Please try refreshing the page.
                    </p>
                </div>
            </div>
        );
    }

    // No devices state
    if (userDevices.length === 0) {
        return (
            <div className="mip-my-devices">
                <h3 className="title-large">My Devices</h3>
                <div className="mip-devices-grid">
                    <p className="body-medium">
                        No devices assigned to your account. Please contact your
                        IT administrator.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="mip-my-devices">
            <h3 className="title-large">My Devices</h3>
            <div className="mip-devices-grid">
                {userDevices.map((device, index) => (
                    <div
                        className="mip-device-card"
                        key={`${device.userInventoryId}-${index}`}
                    >
                        <div className="mip-device-card-inner">
                            <div className="mip-device-image-container">
                                <img
                                    src={getDeviceImagePath(device.imageName)}
                                    alt={device.description}
                                    className="mip-device-image"
                                    onError={(e) => {
                                        // Fallback to a default image if the specific image fails to load
                                        const target = e.target as HTMLImageElement;
                                        target.src = getDeviceImagePath(
                                            'hp_laptop_elitebook_645_g10.png'
                                        );
                                    }}
                                />
                            </div>

                            <div>
                                <p className="mip-label-small">{device.name}</p>
                                <p className="mip-label-small">{device.type}</p>
                                <p className="mip-label-medium">{device.description}</p>
                                <p className="mip-label-small">
                                    {device.serialNumber
                                        ? `Serial # ${device.serialNumber}`
                                        : 'No Serial Number'}
                                </p>
                            </div>
                            {device.assignedDate && (
                                <p
                                    className="label-small"
                                    style={{ color: '#666', fontSize: '0.8em' }}
                                >
                                    Assigned:{' '}
                                    {new Date(
                                        device.assignedDate
                                    ).toLocaleDateString()}
                                </p>
                            )}
                        </div>
                 
                    </div>
                ))}
            </div>
        </div>
    );
}

export default MyDevices;
