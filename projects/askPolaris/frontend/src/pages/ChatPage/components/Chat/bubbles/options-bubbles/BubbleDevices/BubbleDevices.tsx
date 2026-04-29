import './BubbleDevices.css';
import { desktop, mobile, specialized } from './bubbleDevices.constants';
import { useState, useEffect, useRef } from 'react';
import { ADSButton, ADSChip } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useChat } from '../../../../../../../context/ChatContext';
import {
    postSelectedOption,
    getWizardSelections,
} from '../../../../../../../api';
import { getUserDevices } from '../../../../../../../api/devices';
import {
    mapUserDevicesToFrontend,
    getDeviceImagePath,
} from '../../../../../../../data/devices';
import type { Device } from '../../../../../../../data/devices';

import greenCheck from '../../../../../../../assets/images/chat/bubbles/check_circle.svg';
import Select from 'react-select/base';

const ITEMS_PER_PAGE = 12;

function DeviceTypeBubble() {
    const [page, setPage] = useState(0);
    const [deviceSelected, setDeviceSelected] = useState<string | null>('');
    const [appCategory, setAppCategory] = useState<{ icon: string; name: string }[]>(desktop);
    const [preInstalled, setPreinstalled] = useState<{ icon: string; name: string }[]>(desktop);
    const [appSelected, setAppSelected] = useState<string | null>('');
    const [showing, setShwoing] = useState(false); // Variable For Carousel State Open Or Close
    const [hasSelected, setHasSelected] = useState(false); // Prevent repeated clicks
    const [previousSelections, setPreviousSelections] = useState<any>({}); // Store previous wizard selections
    const [selectedDevice, setSelectedDevice] = useState<string | null>(null); // Track selected device
    const [selectedSoftware, setSelectedSoftware] = useState<string | null>(
        null
    ); // Track selected software
    const [selectedAppCategory, setSelectedAppCategory] = useState<
        string | null
    >(null); // Track selected app category
    const [userDevices, setUserDevices] = useState<Device[]>([]); // Store user's actual devices
    const [loading, setLoading] = useState(true); // Loading state for devices
    const totalPages = Math.ceil(appCategory.length / ITEMS_PER_PAGE); // Get amount of pages for amount of dots
    const bottomRef = useRef<HTMLDivElement>(null); // Keeps track of scrollability

    const { user } = useAuth();
    const {
        currentStep,
        setCurrentStep,
        chatSessionId,
        isChatStarted,
        loadChatSessionsIfNeeded,
    } = useChat();

    // Load user's devices when component mounts
    useEffect(() => {
        const loadUserDevices = async () => {
            if (user?.UserID) {
                try {
                    setLoading(true);
                    const userDevicesResponse = await getUserDevices(
                        user.UserID
                    );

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
                    setUserDevices([]);
                } finally {
                    setLoading(false);
                }
            }
        };

        loadUserDevices();
    }, [user?.UserID]);

    // Load previous wizard selections when component mounts or chatSessionId changes
    useEffect(() => {
        const loadPreviousSelections = async () => {
            if (chatSessionId) {
                try {
                    const selections = await getWizardSelections(chatSessionId);
                    setPreviousSelections(selections);

                    // If there's a previously selected device, set up the UI accordingly
                    if (selections.device) {
                        setSelectedDevice(selections.device);
                        setDeviceSelected(selections.device);

                        // Find the device to determine its app category
                        const deviceData = userDevices.find(
                            (device) => device.description === selections.device
                        );
                        if (deviceData) {
                            // Determine app category based on device type
                            let appCategory = 'desktop';
                            if (
                                deviceData.type === 'Phone' ||
                                deviceData.type === 'Tablet'
                            ) {
                                appCategory = 'mobile';
                            }

                            handleDeviceSelected(
                                deviceData.description,
                                appCategory,
                                false
                            ); // false to not post again
                        } else if (
                            selections.device === 'Device is not listed'
                        ) {
                            // Handle "Device is not listed" selection
                            setShwoing(true);
                            setSelectedAppCategory('preinstalled'); // Set default category
                        }
                    } else {
                        // No device selected, ensure software carousel is hidden
                        setShwoing(false);
                    }

                    // If there's a previously selected software, set it
                    if (selections.Software) {
                        setSelectedSoftware(selections.Software);
                        setAppSelected(selections.Software);
                    }
                } catch (error) {
                    console.error('Error loading previous selections:', error);
                }
            }
        };

        // Only load selections after user devices are loaded
        if (!loading && userDevices.length > 0) {
            loadPreviousSelections();
        }
    }, [chatSessionId, loading, userDevices]);

    const handleStepCount = () => {
        if (hasSelected) return;
        setHasSelected(true);
        setCurrentStep(currentStep + 1);
    };

    // Carousel Get All Current Apps
    const getCurrentApps = () => {
        return appCategory.slice(
            page * ITEMS_PER_PAGE,
            (page + 1) * ITEMS_PER_PAGE
        );
    };

    // Carousel Go To Next Page Of Apps
    const nextPage = () => {
        setPage((p) => (p + 1) % totalPages);
    };

    // Carousel Go To Previous Page Of Apps
    const prevPage = () => {
        setPage((p) => (p - 1 + totalPages) % totalPages);
    };

    // On app category change start page on first page to avoid going out of bounds
    useEffect(() => {
        setPage(0);
    }, [appCategory]);

    const handleDeviceSelected = (
        selected: string,
        app: string,
        postSelection: boolean = true
    ) => {
        setDeviceSelected(selected);
        setShwoing(true);

        if (app === 'desktop') {
            setAppCategory(desktop);
            setPreinstalled(desktop);
        }

        if (app === 'mobile') {
            setAppCategory(mobile);
            setPreinstalled(mobile);
        }

        if (app === 'specialized') {
            setAppCategory(specialized);
            setPreinstalled(specialized);
        }

        // Set "Pre-installed" as the default selected category
        setSelectedAppCategory('preinstalled');

        if (postSelection) {
            postSelectedOption(
                chatSessionId,
                user?.UserID,
                'device',
                selected
            ).then((success) => {
                // Refresh chat sessions to update the order only if needed
                if (success && user?.UserID && chatSessionId) {
                    loadChatSessionsIfNeeded(user.UserID, chatSessionId);
                }
            });
        }
    };

    const handleAppSelected = (selected: string) => {
        setAppSelected(selected);
    };

    useEffect(() => {
        console.log('Device:', deviceSelected);
        console.log('App:', appSelected);
        setPage(0); //  carousel pages not lining up correctly
    }, [deviceSelected, appSelected, appCategory]);

    // Keeps track of scrollability
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [deviceSelected]);

    // Set default app category to "preinstalled" when carousel becomes visible
    useEffect(() => {
        if (showing && !selectedAppCategory) {
            setSelectedAppCategory('preinstalled');
        }
    }, [showing, selectedAppCategory]);

    // Show loading state
    if (loading) {
        return (
            <div id="bubble-device" className="bubble-ai">
                <p className="title-medium">Loading your devices...</p>
            </div>
        );
    }

    // Show message if no devices found
    if (userDevices.length === 0) {
        return (
            <div id="bubble-device" className="bubble-ai">
                <p className="title-medium">
                    No devices found assigned to your account.
                </p>
                <p className="device-type-bubble-body-tex body-small">
                    Please contact your IT administrator to assign devices to
                    your account.
                </p>
            </div>
        );
    }

    return (
        <>
            {/* Bubble Device */}
            <div id="bubble-device" className="bubble-ai">
                <p className="title-medium">
                    Here is a list of devices issued to you. Is your issue with any of these devices?
                </p>
                <p className="device-type-bubble-body-tex body-small">
                    Select the device
                </p>

                <div className="device-type-bubble-content-selection">
                    {userDevices.map((device, index) => {
                        // Determine app category based on device type
                        let appCategory = 'desktop';
                        if (
                            device.type === 'Phone' ||
                            device.type === 'Tablet'
                        ) {
                            appCategory = 'mobile';
                        }

                        return (
                            <div
                                className={`device-type-bubble-content-selection-button-container ${selectedDevice === device.description ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                                key={index}
                                onClick={() => {
                                    // Prevent changes if actual chatting has started (no visual change)
                                    if (isChatStarted) return;
                                    setSelectedDevice(device.description);
                                    handleDeviceSelected(
                                        device.description,
                                        appCategory,
                                        true
                                    );
                                }}
                            >
                                <ADSButton>
                                    <div className="device-type-bubble-content-selection-icon-container">
                                        <img
                                            src={getDeviceImagePath(
                                                device.imageName
                                            )}
                                            className="device-type-bubble-content-selection-icon"
                                            alt={device.description}
                                            onError={(e) => {
                                                // Fallback to a default image if the specific image fails to load
                                                const target =
                                                    e.target as HTMLImageElement;
                                                target.src = getDeviceImagePath(
                                                    'hp_laptop_elitebook_645_g10.png'
                                                );
                                            }}
                                        />
                                    </div>

                                    <div>
                                        <p className="device-type-bubble-content-selection-body label-smal">{device.name}</p>
                                        <p className="device-type-bubble-content-selection-body label-smal">{device.type}</p>
                                        <p className="device-type-bubble-content-selection-title label-mediu">
                                            {device.description}
                                        </p>
                                        <p className="device-type-bubble-content-selection-body label-smal">
                                            {device.serialNumber
                                                ? `Serial #${device.serialNumber}`
                                                : 'No Serial'}
                                        </p>
                                    </div>
                                </ADSButton>

                                {selectedDevice === device.description && (
                                    <img
                                        src={greenCheck}
                                        className="device-type-bubble-content-selection-check"
                                    />
                                )}
                            </div>
                        );
                    })}
                </div>

                <div
                    className={`bubble-button-chip-container ${isChatStarted ? 'chat-disabled' : ''}`}
                    onClick={async () => {
                        // Prevent changes if actual chatting has started (no visual change)
                        if (isChatStarted) return;
                        setSelectedDevice('Device is not listed');
                        setDeviceSelected('Device is not listed');
                        setShwoing(true);
                        setSelectedAppCategory('preinstalled'); // Set default category
                        const success = await postSelectedOption(
                            chatSessionId,
                            user?.UserID,
                            'device',
                            'Device is not listed'
                        );

                        // Refresh chat sessions to update the order only if needed
                        if (success && user?.UserID && chatSessionId) {
                            await loadChatSessionsIfNeeded(
                                user.UserID,
                                chatSessionId
                            );
                        }
                    }}
                >
                    <ADSChip>
                        <p className="button-small">Device is not listed</p>
                    </ADSChip>
                </div>
            </div>

            {showing && (
                <>
                    {/* Bubble Device Carousel */}
                    <div id="bubble-device-carousel" className="bubble-ai">
                        {/* Carousel Title */}
                        <p className="title-medium">
                            Here is a list of software available for your
                            device. Which software are you experiencing issues
                            with?
                        </p>
                        <p className="bubble-carousel-title">
                            Select from the list below or type in the chat
                        </p>

                        {/* Carousel Selection Buttons */}
                        <div className="bubble-device-carousel-selection">
                            <div
                                className={`bubble-device-carousel-selection-button-container ${selectedAppCategory === 'preinstalled' ? 'selected' : ''}`}
                                onClick={() => {
                                    setAppCategory(preInstalled);
                                    setSelectedAppCategory('preinstalled');
                                }}
                            >
                                <ADSButton>
                                    <p className="label-large">Pre-installed</p>
                                </ADSButton>
                            </div>

                            <div
                                className={`bubble-device-carousel-selection-button-container ${selectedAppCategory === 'specialized' ? 'selected' : ''}`}
                                onClick={() => {
                                    setAppCategory(specialized);
                                    setSelectedAppCategory('specialized');
                                }}
                            >
                                <ADSButton>
                                    <p className="label-large">Specialized</p>
                                </ADSButton>
                            </div>
                        </div>

                        {/* Carousel Grid Category Buttons */}
                        <div className="app-grid-wrapper">
                            {getCurrentApps().map((app, index) => (
                                <div
                                    className={`app-grid-button-container ${selectedSoftware === app.name ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                                    key={index}
                                    onClick={async () => {
                                        // Prevent changes if actual chatting has started (no visual change)
                                        if (isChatStarted) return;
                                        setSelectedSoftware(app.name);
                                        handleAppSelected(app.name);
                                        const success =
                                            await postSelectedOption(
                                                chatSessionId,
                                                user?.UserID,
                                                'Software',
                                                app.name
                                            );
                                        handleStepCount();

                                        // Refresh chat sessions to update the order only if needed
                                        if (
                                            success &&
                                            user?.UserID &&
                                            chatSessionId
                                        ) {
                                            await loadChatSessionsIfNeeded(
                                                user.UserID,
                                                chatSessionId
                                            );
                                        }
                                    }}
                                >
                                    <div className="app-grid-button">
                                        <ADSButton>
                                            <img
                                                src={app.icon}
                                                className="app-grid-icon"
                                                alt={app.name}
                                            />
                                            <p className="app-grid-body">
                                                {app.name}
                                            </p>
                                        </ADSButton>

                                        {selectedSoftware === app.name && (
                                            <img
                                                src={greenCheck}
                                                className="bubble-device-carousel-selection-check"
                                            />
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Carousel Navigation */}
                        <div className="carousel-navigation-wrapper">
                            <div className="carousel-navigation">
                                <button
                                    onClick={() => {
                                        // Prevent changes if actual chatting has started (no visual change)
                                        if (isChatStarted) return;
                                        prevPage();
                                    }}
                                    className={`carousel-arrow ${isChatStarted ? 'chat-disabled' : ''}`}
                                >
                                    <span className="material-symbols-outlined carousel-arrow-material-symbols">
                                        arrow_back_ios
                                    </span>
                                </button>
                                <div className="carousel-dots">
                                    {Array.from({ length: totalPages }).map(
                                        (_, i) => (
                                            <span
                                                key={i}
                                                className={`dot ${i === page ? 'active' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                                                onClick={() => {
                                                    // Prevent changes if actual chatting has started (no visual change)
                                                    if (isChatStarted) return;
                                                    setPage(i);
                                                }}
                                            />
                                        )
                                    )}
                                </div>
                                <button
                                    onClick={() => {
                                        // Prevent changes if actual chatting has started (no visual change)
                                        if (isChatStarted) return;
                                        nextPage();
                                    }}
                                    className={`carousel-arrow ${isChatStarted ? 'chat-disabled' : ''}`}
                                >
                                    <span className="material-symbols-outlined carousel-arrow-material-symbols">
                                        arrow_forward_ios
                                    </span>
                                </button>
                            </div>
                        </div>

                        {/* Carousel Button Not Listed */}
                        <div
                            className={`bubble-button-chip-container ${isChatStarted ? 'chat-disabled' : ''}`}
                            onClick={async () => {
                                // Prevent changes if actual chatting has started (no visual change)
                                if (isChatStarted) return;
                                setSelectedSoftware('Not listed');
                                setAppSelected('Not listed');
                                const success = await postSelectedOption(
                                    chatSessionId,
                                    user?.UserID,
                                    'Software',
                                    'Not listed'
                                );
                                handleStepCount();

                                // Refresh chat sessions to update the order only if needed
                                if (success && user?.UserID && chatSessionId) {
                                    await loadChatSessionsIfNeeded(
                                        user.UserID,
                                        chatSessionId
                                    );
                                }
                            }}
                        >
                            <ADSChip>
                                <p className="button-small">Not listed</p>
                            </ADSChip>
                        </div>
                    </div>
                </>
            )}

            {/* Keeps track of scrollability */}
            <div ref={bottomRef} />
        </>
    );
}

export default DeviceTypeBubble;
