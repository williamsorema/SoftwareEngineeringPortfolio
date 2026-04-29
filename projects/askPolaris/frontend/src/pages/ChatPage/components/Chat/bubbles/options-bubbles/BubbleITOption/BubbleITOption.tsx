import './BubbleITOption.css';
import { useState, useEffect } from 'react';
import { ADSChip } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useChat } from '../../../../../../../context/ChatContext';
import {
    postSelectedOption,
    getWizardSelections,
} from '../../../../../../../api';
import selections from './bubbleITOption.constant';

import ChatUserAvatar from '../../helper-bubbles/ChatUserAvatar/ChatUserAvatar';

function BubbleChatEntryUser() {
    const { user } = useAuth();
    const {
        currentStep,
        setCurrentStep,
        chatSessionId,
        isPendingSession,
        activateSession,
        isChatStarted,
        loadChatSessionsIfNeeded,
    } = useChat();

    const [previousSelections, setPreviousSelections] = useState<any>({}); // Store previous wizard selections
    const [selectedOption, setSelectedOption] = useState<string | null>(null); // Track selected option
    const [hasProgressed, setHasProgressed] = useState(false); // Track if we've progressed to next step

    // Load previous wizard selections when component mounts or chatSessionId changes
    useEffect(() => {
        const loadPreviousSelections = async () => {
            if (chatSessionId) {
                try {
                    const selections = await getWizardSelections(chatSessionId);
                    setPreviousSelections(selections);

                    // If there's a previously selected HelpNeeded option, set it
                    if (selections.HelpNeeded) {
                        setSelectedOption(selections.HelpNeeded);
                        setHasProgressed(true); // They've already progressed
                    } else {
                        // No selection exists, reset state
                        setSelectedOption(null);
                        setHasProgressed(false);
                    }
                } catch (error) {
                    console.error('Error loading previous selections:', error);
                }
            }
        };

        loadPreviousSelections();
    }, [chatSessionId]);

    const handleSelection = async (label: string) => {
        // Prevent changes if actual chatting has started (no visual change)
        if (isChatStarted) return;

        // Always allow selection changes
        setSelectedOption(label);

        // Activate session on first wizard interaction
        if (isPendingSession) {
            activateSession();
        }

        // Only progress to next step if this is the first selection
        if (!hasProgressed) {
            setHasProgressed(true);
            setCurrentStep(currentStep + 1);
        }

        // Always update the backend with the new selection
        const success = await postSelectedOption(
            chatSessionId,
            user?.UserID,
            'HelpNeeded',
            label
        );

        // Refresh chat sessions to update the order only if needed
        if (success && user?.UserID && chatSessionId) {
            await loadChatSessionsIfNeeded(user.UserID, chatSessionId);
        }
    };

    return (
        <div className="user-chat-entry">
            <ChatUserAvatar />

            <div className="user-chat-entry-bubble">
                {selections.map((selection, index) => (
                    <div
                        className={`user-chat-entry-bubble-button ${selectedOption === selection.body ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                        onClick={() => handleSelection(`${selection.body}`)}
                        key={index}
                    >
                        <ADSChip>
                            <img
                                src={selection.icon}
                                className="user-chat-entry-bubble-icons"
                                alt={selection.alt}
                            />
                            <p>{selection.body}</p>
                        </ADSChip>
                    </div>
                ))}
            </div>
        </div>
    );
}

export default BubbleChatEntryUser;
