import './VpnTypeBubble.css';
import { useState, useEffect } from 'react';
import { ADSButton, ADSChip } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useChat } from '../../../../../../../context/ChatContext';
import {
    postSelectedOption,
    getWizardSelections,
} from '../../../../../../../api';

import cisco from '../../../../../../../assets/images/chat/bubbles/vpn_type_bubble/vpn_cisco.svg';
import usaf from '../../../../../../../assets/images/chat/bubbles/vpn_type_bubble/vpn_usaf.svg';
import greenCheck from '../../../../../../../assets/images/chat/bubbles/check_circle.svg';

function VpnTypeBubble() {
    const { user } = useAuth();
    const {
        currentStep,
        setCurrentStep,
        chatSessionId,
        isChatStarted,
        loadChatSessionsIfNeeded,
    } = useChat();
    const [selectedVpn, setSelectedVpn] = useState<string | null>(null);
    const [hasProgressed, setHasProgressed] = useState(false);

    // Load previous wizard selections when component mounts or chatSessionId changes
    useEffect(() => {
        const loadPreviousSelections = async () => {
            if (chatSessionId) {
                try {
                    const selections = await getWizardSelections(chatSessionId);

                    // If there's a previously selected VPN, set it
                    if (selections.VpnType) {
                        setSelectedVpn(selections.VpnType);
                        setHasProgressed(true);
                    }
                } catch (error) {
                    console.error('Error loading previous selections:', error);
                }
            }
        };

        loadPreviousSelections();
    }, [chatSessionId]);

    const handleVpnSelection = async (vpnType: string) => {
        // Prevent changes if actual chatting has started (no visual change)
        if (isChatStarted) return;

        setSelectedVpn(vpnType);
        const success = await postSelectedOption(
            chatSessionId,
            user?.UserID,
            'VpnType',
            vpnType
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

    const vpnOptions = [
        { name: 'Cisco JRSS VPN', icon: cisco, value: 'Cisco JRSS VPN' },
        { name: 'USAF VPN Client', icon: usaf, value: 'USAF VPN Client' },
    ];

    return (
        <div className="vpn-type-bubble">
            <p className="title-medium">
                Which VPN client are you experiencing an issue?
            </p>

            <p className="body-small">Select the VPN</p>

            <div className="vpn-type-bubble-content-selection">
                {vpnOptions.map((vpn, index) => (
                    <div
                        key={index}
                        className={`vpn-type-bubble-content-selection-button-container ${selectedVpn === vpn.value ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                        onClick={() => handleVpnSelection(vpn.value)}
                    >
                        <ADSButton>
                            <img
                                src={vpn.icon}
                                className="vpn-type-bubble-content-selection-icon"
                                alt={vpn.name}
                            />
                            <p className="vpn-type-bubble-content-selection-text label-medium">
                                {vpn.name}
                            </p>
                        </ADSButton>
                        {selectedVpn === vpn.value && (
                            <img
                                src={greenCheck}
                                className="vpn-type-bubble-content-selection-check"
                            />
                        )}
                    </div>
                ))}
            </div>

            <div
                className={`bubble-button-chip-container ${isChatStarted ? 'chat-disabled' : ''}`}
                onClick={() => handleVpnSelection('Not listed')}
            >
                <ADSChip>
                    <p className="button-small">Not listed</p>
                </ADSChip>
            </div>
        </div>
    );
}

export default VpnTypeBubble;
