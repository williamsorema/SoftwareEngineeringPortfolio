import './NetworkTypeBubble.css';
import { useState, useEffect } from 'react';
import { ADSButton, ADSChip } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useChat } from '../../../../../../../context/ChatContext';
import {
    postSelectedOption,
    getWizardSelections,
} from '../../../../../../../api';

import wifi from '../../../../../../../assets/images/chat/bubbles/network_type_bubble/wifi.svg';
import bluetooth from '../../../../../../../assets/images/chat/bubbles/network_type_bubble/bluetooth.svg';
import vpn from '../../../../../../../assets/images/chat/bubbles/network_type_bubble/vpn.svg';
import firewall from '../../../../../../../assets/images/chat/bubbles/network_type_bubble/firewall.svg';
import other from '../../../../../../../assets/images/chat/bubbles/network_type_bubble/other.svg';
import greenCheck from '../../../../../../../assets/images/chat/bubbles/check_circle.svg';

function NetworkTypeBubble() {
    const { user } = useAuth();
    const {
        currentStep,
        setCurrentStep,
        chatSessionId,
        isChatStarted,
        loadChatSessionsIfNeeded,
    } = useChat();
    const [selectedNetwork, setSelectedNetwork] = useState<string | null>(null);
    const [hasProgressed, setHasProgressed] = useState(false);

    // Load previous wizard selections when component mounts or chatSessionId changes
    useEffect(() => {
        const loadPreviousSelections = async () => {
            if (chatSessionId) {
                try {
                    const selections = await getWizardSelections(chatSessionId);

                    // If there's a previously selected network type, set it
                    if (selections.NetworkType) {
                        setSelectedNetwork(selections.NetworkType);
                        setHasProgressed(true);
                    }
                } catch (error) {
                    console.error('Error loading previous selections:', error);
                }
            }
        };

        loadPreviousSelections();
    }, [chatSessionId]);

    const handleNetworkSelection = async (networkType: string) => {
        // Prevent changes if actual chatting has started (no visual change)
        if (isChatStarted) return;

        setSelectedNetwork(networkType);
        const success = await postSelectedOption(
            chatSessionId,
            user?.UserID,
            'NetworkType',
            networkType
        );

        // Refresh chat sessions to update the order only if needed
        if (success && user?.UserID && chatSessionId) {
            await loadChatSessionsIfNeeded(user.UserID, chatSessionId);
        }

        // Only progress to next step if this is the first selection
        if (!hasProgressed) {
            setHasProgressed(true);
            setCurrentStep(currentStep + 1);
        }
    };

    const networkOptions = [
        { name: 'Wi-Fi', icon: wifi, value: 'Wi-Fi' },
        { name: 'Bluetooth', icon: bluetooth, value: 'Bluetooth' },
        { name: 'VPN', icon: vpn, value: 'VPN' },
        { name: 'Firewall', icon: firewall, value: 'Firewall' },
        { name: 'Not Sure', icon: other, value: 'Not Sure' },
    ];

    return (
        <div className="network-type-bubble">
            <p className="title-medium">
                Which of the following network and connectivity issues are you
                experiencing?
            </p>
            <div className="network-type-bubble-content-selection">
                {networkOptions.map((network, index) => (
                    <div
                        key={index}
                        className={`network-type-bubble-content-selection-button-container ${selectedNetwork === network.value ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                        onClick={async () => {
                            // Prevent changes if actual chatting has started (no visual change)
                            if (isChatStarted) return;
                            setSelectedNetwork(network.value);
                            await handleNetworkSelection(network.value);
                        }}
                    >
                        <ADSButton>
                            <img
                                src={network.icon}
                                className="network-type-bubble-content-selection-icon"
                                alt={`${network.name} Option`}
                            />
                            <p className="label-medium">{network.name}</p>
                        </ADSButton>
                        {selectedNetwork === network.value && (
                            <img
                                src={greenCheck}
                                className="network-type-bubble-content-selection-check"
                            />
                        )}
                    </div>
                ))}
            </div>

            <div
                className={`bubble-button-chip-container ${isChatStarted ? 'chat-disabled' : ''}`}
                onClick={() => handleNetworkSelection('Not Sure')}
            >
                <ADSChip>
                    <p className="button-small">Not Sure</p>
                </ADSChip>
            </div>
        </div>
    );
}

export default NetworkTypeBubble;
