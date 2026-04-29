import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Tabs, Tab } from '@sscatlas/atlas-design-system-react';
import { useOnboarding } from '../../context/OnboardingContext';
import {
    Device,
    TAB_CONFIG,
    getDeviceImagePath,
    mapBackendDevicesToFrontend,
} from '../../data/devices';
import { getDeviceOptions, assignDevicesToUser } from '../../api/devices';
import './SelectDevicesPage.css';
import PagesURL from '../../router/routes';

// Interface for the underlying AdsTab element's properties we might access
interface AdsTabElement extends HTMLElement {
    id: string;
    active: boolean;
    variant?: string;
}

const SelectDevicesPage: React.FC = () => {
    const navigate = useNavigate();
    const { onboardingData, updateOnboardingData } = useOnboarding();

    const [activeTabKey, setActiveTabKey] = useState<string>(
        TAB_CONFIG[0]?.key || ''
    );
    const [selectedDeviceIds, setSelectedDeviceIds] = useState<string[]>(
        onboardingData.selectedDevices || []
    );
    const [showError, setShowError] = useState(false);
    const [devices, setDevices] = useState<Device[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    const tabsContainerRef = useRef<any>(null);
    const errorRef = useRef<HTMLParagraphElement>(null);

    // Fetch devices from API on component mount
    useEffect(() => {
        const fetchDevices = async () => {
            try {
                setIsLoading(true);
                const backendDevices = await getDeviceOptions();
                const mappedDevices =
                    mapBackendDevicesToFrontend(backendDevices);
                setDevices(mappedDevices);
            } catch (error) {
                console.error('Error fetching devices:', error);
                // Fallback to empty array if API fails
                setDevices([]);
            } finally {
                setIsLoading(false);
            }
        };

        fetchDevices();
    }, []);

    useEffect(() => {
        if (showError && errorRef.current) {
            errorRef.current.scrollIntoView({
                behavior: 'smooth',
                block: 'center',
            });
        }
    }, [showError]);

    const handleTabClick = (event: React.MouseEvent<HTMLElement>) => {
        let clickedTabElement = event.target as HTMLElement;
        let tabKey: string | null = null;

        while (clickedTabElement && clickedTabElement !== event.currentTarget) {
            const id = clickedTabElement.id;
            if (id && TAB_CONFIG.some((tabConfig) => tabConfig.key === id)) {
                tabKey = id;
                break;
            }
            clickedTabElement = clickedTabElement.parentElement as HTMLElement;
        }

        if (tabKey && activeTabKey !== tabKey) {
            setActiveTabKey(tabKey);
        }
    };

    const calculatedActiveTabIndex = TAB_CONFIG.findIndex(
        (tab) => tab.key === activeTabKey
    );

    const toggleDeviceSelection = (deviceId: string) => {
        setSelectedDeviceIds((prevSelected) =>
            prevSelected.includes(deviceId)
                ? prevSelected.filter((id) => id !== deviceId)
                : [...prevSelected, deviceId]
        );
    };

    const buildDevicePayload = () => {
        // Map selectedDeviceIds to the new UserInventory backend format
        const selectedDevices = devices.filter((device) =>
            selectedDeviceIds.includes(device.id)
        );

        return selectedDevices.map((device) => ({
            deviceId: parseInt(device.id),
            serialNumber: '', // Will be filled in later by admin or through separate process
            notes: `Selected during onboarding - ${device.type}: ${device.description}`,
        }));
    };

    const handleNext = async () => {
        if (selectedDeviceIds.length === 0) {
            setShowError(true);
            return;
        }

        setShowError(false);
        const userId = onboardingData.userId;
        if (!userId) {
            alert('User ID is missing. Please complete registration first.');
            return;
        }

        const devicePayload = buildDevicePayload();

        try {
            console.log('Assigning devices to user:', userId);
            console.log('Device payload:', devicePayload);

            const success = await assignDevicesToUser(userId, devicePayload);

            if (success) {
                console.log('Devices assigned successfully');
                updateOnboardingData({ selectedDevices: selectedDeviceIds });
                navigate(PagesURL.selfAssessmentIntro);
            } else {
                throw new Error('Failed to assign devices');
            }
        } catch (error) {
            console.error('Error saving devices:', error);
            alert('There was an error saving your devices. Please try again.');
        }
    };

    const handleCancel = () => {
        navigate(PagesURL.profileSetup);
    };

    const currentTabConfig = TAB_CONFIG.find((tab) => tab.key === activeTabKey);
    const devicesForCurrentTab = devices.filter((device) =>
        currentTabConfig?.types.includes(device.type)
    );

    // Show loading state
    if (isLoading) {
        return (
            <div className="select-devices-page">
                <div className="select-devices-main">
                    <div className="select-devices-container">
                        <h1 className="page-title">
                            Select your issued devices
                        </h1>
                        <p className="page-subtitle">Loading devices...</p>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="select-devices-page">
            <div className="select-devices-main">
                <div className="select-devices-container">
                    <h1 className="page-title">Select your issued devices</h1>
                    <p className="page-subtitle">
                        Select the devices issued to you so Polaris can
                        personalize support and troubleshoot faster based on
                        your specific setup.
                    </p>

                    <div className="device-tabs-container">
                        <Tabs
                            ref={tabsContainerRef}
                            onClick={handleTabClick}
                            activeTabIndex={
                                calculatedActiveTabIndex === -1
                                    ? 0
                                    : calculatedActiveTabIndex
                            }
                            className="device-tabs"
                        >
                            {TAB_CONFIG.map((tabInfo) => (
                                <Tab
                                    key={tabInfo.key}
                                    id={tabInfo.key}
                                    variant="secondary"
                                >
                                    {tabInfo.label}
                                </Tab>
                            ))}
                        </Tabs>
                    </div>
                </div>

                <div className="devices-grid">
                    {devicesForCurrentTab.map((device) => (
                        <div
                            key={device.id}
                            className={`device-card ${selectedDeviceIds.includes(device.id) ? 'selected' : ''}`}
                            onClick={() => toggleDeviceSelection(device.id)}
                        >
                            <div className="device-image-placeholder">
                                <img
                                    src={getDeviceImagePath(device.imageName)}
                                    alt={device.description}
                                />
                                {selectedDeviceIds.includes(device.id) && (
                                    <div className="selected-indicator">
                                        <svg
                                            xmlns="http://www.w3.org/2000/svg"
                                            viewBox="0 0 24 24"
                                            fill="currentColor"
                                            width="24px"
                                            height="24px"
                                        >
                                            <path
                                                d="M0 0h24v24H0z"
                                                fill="none"
                                            />
                                            <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" />
                                        </svg>
                                    </div>
                                )}
                            </div>
                            <div className="device-info">
                                <p className="device-name">{device.name}</p>
                                <p className="device-type">{device.type}</p>
                                <p className="device-model">
                                    {device.description.startsWith(device.type)
                                        ? device.description
                                              .substring(device.type.length)
                                              .trim()
                                        : device.description}
                                </p>
                            </div>
                        </div>
                    ))}
                </div>

                {showError && (
                    <p ref={errorRef} className="validation-error">
                        Please select at least one device to continue.
                    </p>
                )}
                <div className="select-devices-footer">
                    <button
                        type="button"
                        className="btn btn-primary next-step-btn"
                        onClick={handleNext}
                    >
                        Next: IT Self-Assessment
                    </button>
                    <button
                        type="button"
                        className="btn btn-secondary cancel-btn-profile"
                        onClick={handleCancel}
                    >
                        Cancel
                    </button>
                </div>
            </div>
        </div>
    );
};

export default SelectDevicesPage;
