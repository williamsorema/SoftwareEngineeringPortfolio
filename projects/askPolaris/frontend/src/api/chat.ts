// Get Current Chat Session By Fetching The Users Session ID
export const getChatSession = async (
    chatSessionId: string | null,
    setChatSession: React.Dispatch<React.SetStateAction<any[]>>
) => {
    try {
        const response = await fetch(
            `http://localhost:5001/api/chat/history/${chatSessionId}`,
            {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            }
        );

        const data = await response.json();

        console.log(data);

        if (Array.isArray(data)) {
            setChatSession(data);
        } else {
            console.log('Unexpected response format');
        }
    } catch (error) {
        console.error('There was error:', error);
    }
};

// New: Get paginated chat session with lazy loading
export const getChatSessionPaginated = async (
    chatSessionId: string | null,
    page: number = 0,
    limit: number = 20
): Promise<{
    messages: any[];
    hasMore: boolean;
    totalCount: number;
    page: number;
} | null> => {
    if (!chatSessionId) return null;

    try {
        const response = await fetch(
            `http://localhost:5001/api/chat/history/${chatSessionId}/paginated?page=${page}&limit=${limit}`,
            {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            }
        );

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log('Paginated chat data:', data);

        return {
            messages: Array.isArray(data.messages) ? data.messages : [],
            hasMore: data.hasMore || false,
            totalCount: data.totalCount || 0,
            page: data.page || page,
        };
    } catch (error) {
        console.error('Error fetching paginated chat session:', error);
        return null;
    }
};

// Create a pending session if none exists and this is an empty chat
export const createPendingSession = async (
    user: any | null,
    setChatSessionId: (id: string | null) => void,
    setIsPendingSession: (pending: boolean) => void
) => {
    console.log('🔄 [FRONTEND DEBUG] createPendingSession called for user:', user?.UserID);
    
    if (!user?.UserID) {
        console.log('❌ [FRONTEND DEBUG] No user ID provided, cannot create session');
        return;
    }

    try {
        console.log('🌐 [FRONTEND DEBUG] Making request to create new session...');
        const response = await fetch('http://localhost:5001/api/chat/session', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ userId: user.UserID }),
        });

        console.log('📥 [FRONTEND DEBUG] Session creation response status:', response.status);
        const data = await response.json();
        console.log('📄 [FRONTEND DEBUG] Session creation response data:', data);

        if (data.sessionId) {
            console.log('✅ [FRONTEND DEBUG] New session created:', data.sessionId);
            setChatSessionId(data.sessionId);
            setIsPendingSession(true);
            console.log('🎯 [FRONTEND DEBUG] Session state updated in frontend');
        } else {
            console.error('❌ [FRONTEND DEBUG] No session ID in response');
        }
    } catch (error) {
        console.error('❌ [FRONTEND DEBUG] Error creating pending session:', error);
    }
};

// API Post Call For Selected Options For AI Prompt Building
export const postSelectedOption = async (
    chatSessionId: string | null,
    UserId: string | null | undefined,
    key: string,
    value: string
): Promise<boolean> => {
    try {
        const response = await fetch(
            `http://localhost:5001/api/wizard/${chatSessionId}/select`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ userId: UserId, key, value }),
            }
        );

        const data = await response.json();

        if (data.sessionId) {
            console.log('Successful:', data);
            console.log(UserId, key, value);
            return true;
        } else {
            alert('Failed to get session ID');
            return false;
        }
    } catch (error) {
        console.error('There was error:', error);
        return false;
    }
};

// Simple cache for wizard selections to prevent multiple API calls
const wizardSelectionsCache = new Map<string, any>();

// API Get Call For Retrieving Selected Options From Previous Sessions
export const getWizardSelections = async (
    chatSessionId: string | null
): Promise<any> => {
    if (!chatSessionId) {
        return {};
    }

    // Check cache first
    if (wizardSelectionsCache.has(chatSessionId)) {
        console.log(
            'Returning cached wizard selections for session:',
            chatSessionId
        );
        return wizardSelectionsCache.get(chatSessionId);
    }

    try {
        const response = await fetch(
            `http://localhost:5001/api/wizard/${chatSessionId}/selections`,
            {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            }
        );

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log('Wizard selections retrieved:', data);

        // Cache the result
        wizardSelectionsCache.set(chatSessionId, data);

        return data;
    } catch (error) {
        console.error('Error fetching wizard selections:', error);
        return {};
    }
};

// Function to clear cache when needed (e.g., when switching sessions)
export const clearWizardSelectionsCache = (chatSessionId?: string) => {
    if (chatSessionId) {
        wizardSelectionsCache.delete(chatSessionId);
    } else {
        wizardSelectionsCache.clear();
    }
};

// API Post Call For AI Chat Response
export const postChatPrompt = async (
    chatSessionId: string | null,
    question: string | null,
    user_id: string | null | undefined,
    setChatMessage: (msg: string) => void,
    include_files: string = 'auto',
    file?: File | null
): Promise<{ response: string | null; uploadedFile?: any } | null> => {
    console.log('🚀 [FRONTEND DEBUG] postChatPrompt called with:');
    console.log('  - Session ID:', chatSessionId);
    console.log('  - Question:', question);
    console.log('  - User ID:', user_id);
    console.log('  - Include files:', include_files);
    console.log('  - File attached:', !!file);

    if (!chatSessionId || !question || !user_id) {
        console.error('❌ [FRONTEND DEBUG] Missing required parameters');
        return null;
    }

    try {
        // Always use FormData for consistency
        const formData = new FormData();
        formData.append('question', question);
        formData.append('user_id', user_id);
        formData.append('mock', 'false');
        formData.append('include_files', include_files);
        formData.append('stream', 'true'); // Enable streaming

        // Add file if provided
        if (file) {
            formData.append('file', file);
            console.log('📎 [FRONTEND DEBUG] File attached:', file.name);
        }

        const url = `http://localhost:5001/api/${chatSessionId}/ask`;
        console.log('🌐 [FRONTEND DEBUG] Making streaming request to:', url);

        const response = await fetch(url, {
            method: 'POST',
            body: formData,
            // Don't set Content-Type header - let browser set it with boundary
        });

        console.log('📥 [FRONTEND DEBUG] Response status:', response.status);

        if (!response.ok) {
            console.error('❌ [FRONTEND DEBUG] HTTP error:', response.status);
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        // Check if this is a streaming response
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/plain')) {
            // Handle streaming response
            console.log('🌊 [FRONTEND DEBUG] Handling streaming response...');
            return await handleStreamingResponse(response, setChatMessage);
        } else {
            // Handle regular JSON response (fallback)
            console.log('📄 [FRONTEND DEBUG] Handling regular JSON response...');
            const data = await response.json();
            console.log('📄 [FRONTEND DEBUG] Response data:', data);

            if (data.error) {
                console.error('❌ [FRONTEND DEBUG] API error:', data.error);
                return null;
            }

            // The backend returns the AI response in the 'answer' field
            const aiResponse =
                data.answer || data.response || 'No response from AI.';

            console.log('✅ [FRONTEND DEBUG] AI Response received:', aiResponse);
            console.log('🎯 [FRONTEND DEBUG] Setting chat message...');
            setChatMessage(aiResponse);

            return {
                response: aiResponse,
                uploadedFile: data.uploaded_file,
            };
        }
    } catch (error) {
        console.error('❌ [FRONTEND DEBUG] Error in postChatPrompt:', error);
        return null;
    }
};

// New function to handle streaming responses
async function handleStreamingResponse(
    response: Response,
    setChatMessage: (msg: string) => void
): Promise<{ response: string | null; uploadedFile?: any } | null> {
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();
    
    if (!reader) {
        console.error('❌ [STREAMING] No reader available');
        return null;
    }

    let fullResponse = '';
    let metadata: any = {};
    let uploadedFile: any = undefined;

    try {
        while (true) {
            const { done, value } = await reader.read();
            
            if (done) {
                console.log('✅ [STREAMING] Stream completed');
                break;
            }

            const chunk = decoder.decode(value, { stream: true });
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = line.slice(6); // Remove "data: " prefix
                    
                    if (data === '[DONE]') {
                        console.log('✅ [STREAMING] Received stream end marker');
                        break;
                    }

                    try {
                        const parsed = JSON.parse(data);
                        
                        // Handle metadata (session info, etc.)
                        if (parsed.sessionId && !metadata.sessionId) {
                            metadata = parsed;
                            uploadedFile = parsed.uploaded_file;
                            console.log('📋 [STREAMING] Received metadata:', metadata);
                        } 
                        // Handle content chunks
                        else if (parsed.content) {
                            fullResponse += parsed.content;
                            console.log('📝 [STREAMING] Chunk received:', parsed.content);
                            // Update the UI with the current response so far
                            setChatMessage(fullResponse);
                        }
                    } catch (e) {
                        console.error('❌ [STREAMING] Failed to parse chunk:', data, e);
                    }
                }
            }
        }

        console.log('✅ [STREAMING] Final response:', fullResponse);
        
        // Final update to make sure we have the complete response
        if (fullResponse) {
            setChatMessage(fullResponse);
        }

        return {
            response: fullResponse || 'No response received',
            uploadedFile: uploadedFile,
        };
        
    } catch (error) {
        console.error('❌ [STREAMING] Error reading stream:', error);
        reader.releaseLock();
        return null;
    } finally {
        reader.releaseLock();
    }
}

// Rename a chat session
export const renameSession = async (
    sessionId: string,
    newTitle: string,
    userId?: string
) => {
    try {
        const response = await fetch(
            `http://localhost:5001/api/chat/session/${sessionId}/rename`,
            {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    title: newTitle,
                    userId: userId,
                }),
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Failed to rename session');
        }

        return data;
    } catch (error) {
        console.error('Error renaming session:', error);
        throw error;
    }
};

// Delete a chat session
export const deleteSession = async (
    sessionId: string,
    userId?: string
) => {
    try {
        const response = await fetch(
            `http://localhost:5001/api/chat/session/${sessionId}`,
            {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    userId: userId,
                }),
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Failed to delete session');
        }

        return data;
    } catch (error) {
        console.error('Error deleting session:', error);
        throw error;
    }
};

// New streaming chat message function
export const postChatMessageStreaming = async (
    chatSessionId: string | null,
    content: string,
    userId: string | null | undefined,
    setChatMessage: (msg: string) => void
): Promise<{ response: string | null; uploadedFile?: any } | null> => {
    console.log('🚀 [STREAMING CHAT] postChatMessageStreaming called with:');
    console.log('  - Session ID:', chatSessionId);
    console.log('  - Content:', content);
    console.log('  - User ID:', userId);

    if (!content || !userId) {
        console.error('❌ [STREAMING CHAT] Missing required parameters');
        return null;
    }

    try {
        const response = await fetch('http://localhost:5001/api/chat/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                userId: userId,
                sessionId: chatSessionId,
                content: content,
                stream: true, // Enable streaming
            }),
        });

        console.log('📥 [STREAMING CHAT] Response status:', response.status);

        if (!response.ok) {
            console.error('❌ [STREAMING CHAT] HTTP error:', response.status);
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        // Check if this is a streaming response
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('text/plain')) {
            // Handle streaming response
            console.log('🌊 [STREAMING CHAT] Handling streaming response...');
            return await handleStreamingResponse(response, setChatMessage);
        } else {
            // Handle regular JSON response (fallback)
            console.log('📄 [STREAMING CHAT] Handling regular JSON response...');
            const data = await response.json();
            console.log('📄 [STREAMING CHAT] Response data:', data);

            if (data.error) {
                console.error('❌ [STREAMING CHAT] API error:', data.error);
                return null;
            }

            // The backend returns the AI response in the 'answer' field
            const aiResponse = data.answer || data.response || 'No response from AI.';

            console.log('✅ [STREAMING CHAT] AI Response received:', aiResponse);
            setChatMessage(aiResponse);

            return {
                response: aiResponse,
                uploadedFile: data.uploaded_file,
            };
        }
    } catch (error) {
        console.error('❌ [STREAMING CHAT] Error in postChatMessageStreaming:', error);
        return null;
    }
};
