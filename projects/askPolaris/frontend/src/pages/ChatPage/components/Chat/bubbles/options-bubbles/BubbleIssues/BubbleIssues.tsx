import './BubbleIssues.css';
import issuesCategory from './bubbbleIssues.constants';
import { useEffect, useState, useRef } from 'react';
import { ADSButton, ADSChip } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useChat } from '../../../../../../../context/ChatContext';
import {
    postSelectedOption,
    getWizardSelections,
} from '../../../../../../../api';

import ringLogo from '../../../../../../../assets/images/chat/bubbles/ring-logo.svg';
import greenCheck from '../../../../../../../assets/images/chat/bubbles/check_circle.svg';

function BubbleCategory() {
    const [subcategories, setSubcategories] = useState<string[]>([]); // Variable To Save Subcategories From issueCategoty
    const [showing, setShwoing] = useState(false); // Variable For Menu State Open Or Close
    const [open, setOpen] = useState(false); // Variable For Menu List State Open Or Close
    const [selected, setSelected] = useState<string | null>('...'); // Variable For Dropdown Info
    const [hasSelected, setHasSelected] = useState(false); // Prevent repeated clicks
    const [previousSelections, setPreviousSelections] = useState<any>({}); // Store previous wizard selections
    const [selectedCategory, setSelectedCategory] = useState<string | null>(
        null
    ); // Track selected category
    const bottomRef = useRef<HTMLDivElement>(null); // Keeps track of scrollability

    const { user } = useAuth();
    const {
        currentStep,
        setCurrentStep,
        chatSessionId,
        isChatStarted,
        loadChatSessionsIfNeeded,
    } = useChat();

    // Load previous wizard selections when component mounts or chatSessionId changes
    useEffect(() => {
        const loadPreviousSelections = async () => {
            if (chatSessionId) {
                // This guard is the key fix. It prevents the effect from re-running
                // and overwriting the user's choice after they've clicked a category.
                if (selectedCategory) {
                    return;
                }

                try {
                    const selections = await getWizardSelections(chatSessionId);
                    setPreviousSelections(selections);

                    // If there's a previously selected IssueType, set up the UI accordingly
                    if (selections.IssueType) {
                        setSelectedCategory(selections.IssueType);

                        // Find the category to get its subcategories
                        const categoryData = issuesCategory.find(
                            (category) => category.text === selections.IssueType
                        );
                        if (categoryData) {
                            setSubcategories(categoryData.subcategories);
                            setShwoing(true);
                        }
                    } else {
                        // No issue type selected, ensure dropdown is hidden
                        setShwoing(false);
                        setSelected('...');
                    }

                    // If there's a previously selected IssueContext, set the dropdown value
                    if (selections.IssueContext) {
                        setSelected(selections.IssueContext);
                    }
                } catch (error) {
                    console.error('Error loading previous selections:', error);
                }
            }
        };

        loadPreviousSelections();
    }, [chatSessionId, selectedCategory]);

    // Function to handle dropdown menu list state from closed to opened
    const handleSelectedOption = (item: string) => {
        setSelected(item);
        setShwoing(true);
        setOpen(false);
    };

    const handleStepCount = () => {
        if (hasSelected) return;
        setHasSelected(true);
        setCurrentStep(currentStep + 1);
    };

    // On Load Console Logs ////////////////////////////////////////////////////////////////////////////////// DELETE LATER
    useEffect(() => {
        console.log(subcategories);
    }, [subcategories]);

    // Slider functionality
    useEffect(() => {
        const slider = document.querySelector('.bubble_content') as HTMLElement;
        let isDown = false;
        let startX: number;
        let scrollLeft: number;

        const mouseDownHandler = (e: MouseEvent) => {
            isDown = true;
            slider.classList.add('active');
            startX = e.pageX - slider.offsetLeft;
            scrollLeft = slider.scrollLeft;
        };

        const mouseLeaveHandler = () => {
            isDown = false;
            slider.classList.remove('active');
        };

        const mouseUpHandler = () => {
            isDown = false;
            slider.classList.remove('active');
        };

        const mouseMoveHandler = (e: MouseEvent) => {
            if (!isDown) return;
            e.preventDefault();
            const x = e.pageX - slider.offsetLeft;
            const walk = (x - startX) * 2; // scroll-fast multiplier
            slider.scrollLeft = scrollLeft - walk;
        };

        slider.addEventListener('mousedown', mouseDownHandler);
        slider.addEventListener('mouseleave', mouseLeaveHandler);
        slider.addEventListener('mouseup', mouseUpHandler);
        slider.addEventListener('mousemove', mouseMoveHandler);

        return () => {
            slider.removeEventListener('mousedown', mouseDownHandler);
            slider.removeEventListener('mouseleave', mouseLeaveHandler);
            slider.removeEventListener('mouseup', mouseUpHandler);
            slider.removeEventListener('mousemove', mouseMoveHandler);
        };
    }, []);

    // Keeps track of scrollability
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [selected, open]);

    return (
        <>
            {/* Category Bubble */}
            <div id="bubble-issue" className="bubble-ai">
                {/* Title */}
                <p className="title-medium">
                    Sure, I can help you with your IT issue. So I can best
                    assist you with your issue, I will be asking you a few
                    questions to provide me with more information. Can you tell
                    me which of the following you need help with?
                </p>

                {/* Bubble Contents */}
                <div className="bubble_content">
                    {/* Map For Issue Category Buttons */}
                    {issuesCategory.map((issues, index) => (
                        // Button Container
                        <div
                            className={`bubble-button-container ${selectedCategory === issues.text ? 'selected' : ''} ${isChatStarted ? 'chat-disabled' : ''}`}
                            onClick={async () => {
                                // Prevent changes if actual chatting has started (no visual change)
                                if (isChatStarted) return;

                                setSubcategories(issues.subcategories);
                                setSelectedCategory(issues.text);
                                handleSelectedOption(issues.text);
                                const success = await postSelectedOption(
                                    chatSessionId,
                                    user?.UserID,
                                    'IssueType',
                                    issues.text
                                );

                                // Refresh chat sessions to update the order only if needed
                                if (success && user?.UserID && chatSessionId) {
                                    await loadChatSessionsIfNeeded(
                                        user.UserID,
                                        chatSessionId
                                    );
                                }
                            }}
                            key={index}
                        >
                            {/* Button For Current Category */}
                            <ADSButton>
                                <div className="bubble-button-logo-container">
                                    <img
                                        src={ringLogo}
                                        alt="Ring Logo"
                                        draggable={false}
                                    />
                                    <span className="material-symbols-outlined bubble-material-symbol">
                                        {issues.logo}
                                    </span>
                                </div>
                                <p className="bubble-button-description">
                                    {issues.text}
                                </p>
                            </ADSButton>

                            {/* Green Check When Focused */}
                            {selectedCategory === issues.text && (
                                <img
                                    src={greenCheck}
                                    className="bubble-check"
                                    alt="Check"
                                />
                            )}
                        </div>
                    ))}
                </div>
            </div>

            {/* Subcategory Dropdown */}
            {showing && (
                <div id="bubble-issue-dropdown " className="bubble-ai">
                    {/* Title */}
                    <p className="title-medium">
                        Which of the following issues are you
                        experiencing?
                    </p>

                    {/* Dropdown Button */}
                    <div className={`custom-dropdown`}>
                        {/* Button For Dropdown */}
                        <button
                            className={isChatStarted ? 'chat-disabled' : ''}
                            onClick={() => {
                                // Prevent changes if actual chatting has started (no visual change)
                                if (isChatStarted) return;
                                setOpen(!open);
                            }}
                        >
                            {selected ?? selected}
                            <span className="material-symbols-outlined dropdown-material-symbol">
                                keyboard_arrow_down
                            </span>
                        </button>

                        {/* Dropdown Menu */}
                        {open && !isChatStarted && (
                            // Dropdown Undordered List
                            <ul className="dropdown-menu">
                                {/* Map For All Dropdown Items From Subcategories */}
                                {subcategories.map((item, i) => (
                                    <li
                                        key={i}
                                        onClick={async () => {
                                            // Prevent changes if actual chatting has started (no visual change)
                                            if (isChatStarted) return;
                                            handleSelectedOption(item);
                                            const success =
                                                await postSelectedOption(
                                                    chatSessionId,
                                                    user?.UserID,
                                                    'IssueContext',
                                                    item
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
                                        {item}
                                    </li>
                                ))}
                            </ul>
                        )}
                    </div>

                    {/* Chip Button */}
                    <div
                        className={`bubble-button-chip-container ${isChatStarted ? 'chat-disabled' : ''}`}
                        onClick={async () => {
                            // Prevent changes if actual chatting has started (no visual change)
                            if (isChatStarted) return;
                            handleSelectedOption('Not sure');
                            const success = await postSelectedOption(
                                chatSessionId,
                                user?.UserID,
                                'IssueContext',
                                'Not sure'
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
                            <p className="button-small">Not sure</p>
                        </ADSChip>
                    </div>
                </div>
            )}

            {/* Keeps track of scrollability */}
            <div ref={bottomRef} />
        </>
    );
}

export default BubbleCategory;
