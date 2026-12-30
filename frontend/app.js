let currentVideoId = null;
let isProcessing = false;

const videoInput = document.getElementById("video-input");
const fileName = document.getElementById("file-name");
const processButton = document.getElementById("process-button");
const processingStatus = document.getElementById("processing-status");
const refreshLibraryButton = document.getElementById("refresh-library-button");
const libraryMessage = document.getElementById("library-message");
const videoLibrary = document.getElementById("video-library");

const videoInfoCard = document.getElementById("video-info-card");
const videoIdElement = document.getElementById("video-id");
const videoFilenameElement = document.getElementById("video-filename");
const videoDurationElement = document.getElementById("video-duration");
const selectedVideoActions = document.getElementById("selected-video-actions");
const selectedVideoMessage = document.getElementById("selected-video-message");
const processSelectedButton = document.getElementById("process-selected-button");

const questionCard = document.getElementById("question-card");
const questionInput = document.getElementById("question-input");
const askButton = document.getElementById("ask-button");

const answerCard = document.getElementById("answer-card");
const answerElement = document.getElementById("answer");
const sourcesCard = document.getElementById("sources-card");
const sourcesElement = document.getElementById("sources");

const chatContent = document.getElementById("chat-content");
const welcomeState = document.getElementById("welcome-state");

const statusText = document.getElementById("status-text");
const statusDot = document.getElementById("status-dot");

const READY_STATUS = "indexed";

function setStatus(message, type = "") {
    if (statusText) statusText.textContent = message;
    if (statusDot) {
        statusDot.classList.toggle("status-dot-error", type === "error");
        statusDot.classList.toggle("status-dot-busy", type === "busy");
    }
}

function showMessage(message, type = "") {
    if (!processingStatus) return;

    processingStatus.textContent = message;
    processingStatus.className = "message";

    if (type) processingStatus.classList.add(type);
    processingStatus.classList.remove("hidden");
}

function hideMessage() {
    if (processingStatus) processingStatus.classList.add("hidden");
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);

    let data;
    try {
        data = await response.json();
    } catch {
        data = null;
    }

    if (!response.ok) {
        const detail = data?.detail;
        const message = typeof detail === "string"
            ? detail
            : `Request failed with status ${response.status}`;

        throw new Error(message);
    }

    return data;
}

function formatTime(seconds) {
    const totalSeconds = Math.max(0, Math.floor(Number(seconds) || 0));
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const remainingSeconds = totalSeconds % 60;

    if (hours > 0) {
        return `${hours}:${String(minutes).padStart(2, "0")}:${String(remainingSeconds).padStart(2, "0")}`;
    }

    return `${minutes}:${String(remainingSeconds).padStart(2, "0")}`;
}

function formatDuration(seconds) {
    if (seconds === null || seconds === undefined || seconds === "") {
        return "Not available";
    }

    return `${formatTime(seconds)} (${Number(seconds).toFixed(1)} seconds)`;
}

function formatDate(value) {
    if (!value) return "Date unavailable";

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Date unavailable";

    return date.toLocaleString();
}

function humanizeStatus(status) {
    if (!status) return "Unknown";
    return status.charAt(0).toUpperCase() + status.slice(1);
}

/*
 * Conversation helpers
 * The chat history is kept in the current page session. Switching videos
 * clears the conversation so questions are not mixed between videos.
 */

function clearChatHistory() {
    if (!chatContent) return;

    // Remove previous conversation messages only.
    chatContent.querySelectorAll(".chat-message").forEach((message) => {
        message.remove();
    });

    // Keep the welcome screen and question input in the DOM.
    if (welcomeState) {
        welcomeState.classList.remove("hidden");
    }

    if (answerCard) {
        answerCard.classList.add("hidden");
    }

    if (sourcesCard) {
        sourcesCard.classList.add("hidden");
    }

    if (answerElement) {
        answerElement.textContent = "";
    }

    if (sourcesElement) {
        sourcesElement.replaceChildren();
    }
}

function addChatMessage(role, message) {
    if (!chatContent) return null;

    if (welcomeState && welcomeState.parentElement === chatContent) {
        welcomeState.classList.add("hidden");
    }

    const messageElement = document.createElement("div");
    messageElement.className = `chat-message ${role === "user" ? "user-message" : "assistant-message"}`;

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";

    const label = document.createElement("span");
    label.className = "chat-message-label";
    label.textContent = role === "user" ? "You" : "VideoRAG";

    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = message;

    bubble.append(label, content);
    messageElement.appendChild(bubble);
    chatContent.appendChild(messageElement);

    chatContent.scrollTop = chatContent.scrollHeight;

    return { messageElement, contentElement: content };
}

function addSourceToMessage(messageElement, source) {
    if (!messageElement || !source) return;

    const sourceItem = document.createElement("div");
    sourceItem.className = "source-item";

    const sourceHeading = document.createElement("p");
    sourceHeading.className = "source-heading";
    sourceHeading.textContent = "Video reference";
    sourceItem.appendChild(sourceHeading);

    const sourceText = document.createElement("p");
    sourceText.className = "source-text";
    sourceText.textContent = source.text || "";
    sourceItem.appendChild(sourceText);

    const timestamp = document.createElement("p");
    timestamp.className = "timestamp";
    timestamp.textContent =
        `Time: ${formatTime(source.start_time)} – ${formatTime(source.end_time)}`;
    sourceItem.appendChild(timestamp);

    if (source.snippet) {
        const video = document.createElement("video");
        video.className = "video-snippet";
        video.controls = true;
        video.preload = "metadata";
        video.playsInline = true;
        video.src = source.snippet;
        sourceItem.appendChild(video);
    }

    messageElement.appendChild(sourceItem);

    if (chatContent) chatContent.scrollTop = chatContent.scrollHeight;
}

function clearPreviousAnswer() {
    if (answerElement) answerElement.textContent = "";
    if (answerCard) answerCard.classList.add("hidden");
    if (sourcesElement) sourcesElement.replaceChildren();
    if (sourcesCard) sourcesCard.classList.add("hidden");
}

function updateSelectedVideoDetails(video) {
    currentVideoId = video.video_id;

    videoIdElement.textContent = video.video_id || "-";
    videoFilenameElement.textContent = video.filename || "-";
    videoDurationElement.textContent = formatDuration(video.duration);

    videoInfoCard.classList.remove("hidden");
    selectedVideoActions.classList.remove("hidden");

    const isIndexed = video.status === READY_STATUS;
    questionCard.classList.toggle("hidden", !isIndexed);
    processSelectedButton.classList.toggle("hidden", isIndexed);

    if (isIndexed) {
        selectedVideoMessage.textContent =
            "This video is indexed and ready for questions.";
    } else {
        selectedVideoMessage.textContent =
            `Current status: ${humanizeStatus(video.status)}. Process it to make it searchable.`;
    }
}

function showSelectedVideo(video, resetConversation = true) {
    updateSelectedVideoDetails(video);

    if (resetConversation) {
        clearChatHistory();
        clearPreviousAnswer();
        questionInput.value = "";
    }
}

function renderLibrary(videos) {
    videoLibrary.replaceChildren();

    if (!videos.length) {
        libraryMessage.textContent =
            "Your library is empty. Upload and process a video to get started.";
        libraryMessage.classList.remove("hidden");
        return;
    }

    libraryMessage.textContent =
        `${videos.length} saved video${videos.length === 1 ? "" : "s"}`;
    libraryMessage.classList.remove("hidden");

    videos.forEach((video) => {
        const item = document.createElement("article");
        const isSelected = currentVideoId === video.video_id;
        item.className = `library-item${isSelected ? " is-selected" : ""}`;

        const selectButton = document.createElement("button");
        selectButton.type = "button";
        selectButton.className = "library-card";
        selectButton.disabled = isSelected;
        selectButton.setAttribute(
            "aria-label",
            `Select video: ${video.filename || "Untitled video"}`
        );

        const thumbnail = document.createElement("div");
        thumbnail.className = "library-thumbnail";

        const image = document.createElement("img");
        image.src =
            `/api/video/library/${encodeURIComponent(video.video_id)}/thumbnail`;
        image.alt = video.filename || "Video thumbnail";
        image.loading = "lazy";
        image.decoding = "async";

        image.addEventListener("error", () => {
            image.remove();
            thumbnail.classList.add("thumbnail-unavailable");
        });

        thumbnail.appendChild(image);

        const badge = document.createElement("span");
        badge.className =
            `status-badge status-${String(video.status || "unknown").toLowerCase()}`;
        badge.textContent = humanizeStatus(video.status);
        thumbnail.appendChild(badge);

        const title = document.createElement("p");
        title.className = "library-item-title";
        title.textContent = video.filename || "Untitled video";
        title.title = title.textContent;

        selectButton.append(thumbnail, title);

        selectButton.addEventListener("click", () => {
            showSelectedVideo(video);
            renderLibrary(videos);
            setStatus("Video selected");
        });

        // Delete button
        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.className = "delete-video-button";
        deleteButton.textContent = "×";
        deleteButton.title = "Remove video";
        deleteButton.setAttribute(
            "aria-label",
            `Remove ${video.filename || "video"}`
        );

        deleteButton.addEventListener("click", async (event) => {
            event.preventDefault();
            event.stopPropagation();

            const confirmed = window.confirm(
                `Permanently delete "${video.filename || "this video"}" and its associated data?`
            );

            if (!confirmed) return;

            await deleteVideo(video.video_id);
        });

        item.append(selectButton, deleteButton);
        videoLibrary.appendChild(item);
    });
}

async function deleteVideo(videoId) {
    try {
        setStatus("Deleting video...", "busy");

        await apiRequest(`/api/video/${encodeURIComponent(videoId)}`, {
            method: "DELETE"
        });

        if (currentVideoId === videoId) {
            currentVideoId = null;

            videoInfoCard.classList.add("hidden");
            selectedVideoActions.classList.add("hidden");
            questionCard.classList.add("hidden");
            processSelectedButton.disabled = false;
            questionInput.value = "";

            clearChatHistory();
            clearPreviousAnswer();
        }

        await loadLibrary();
        setStatus("Video deleted successfully");

    } catch (error) {
        console.error("Could not delete video:", error);

        setStatus("Could not delete video", "error");

        window.alert(
            `Could not delete the video.\n\n${error.message}\n\nIf the DELETE endpoint has not yet been added to the backend, this is expected.`
        );
    }
}

async function loadLibrary() {
    refreshLibraryButton.disabled = true;
    libraryMessage.textContent = "Loading your video library...";
    libraryMessage.classList.remove("hidden");

    try {
        const result = await apiRequest("/api/video/library");
        const videos = Array.isArray(result.videos) ? result.videos : [];

        renderLibrary(videos);

        if (currentVideoId) {
            const selected = videos.find(
                (video) => video.video_id === currentVideoId
            );

            if (selected) {
                // Refresh selected-video details without erasing the chat history.
                showSelectedVideo(selected, false);
                renderLibrary(videos);
            } else {
                currentVideoId = null;
                videoInfoCard.classList.add("hidden");
                selectedVideoActions.classList.add("hidden");
                questionCard.classList.add("hidden");
                clearChatHistory();
            }
        }

    } catch (error) {
        console.error("Could not load video library:", error);

        libraryMessage.textContent =
            `Could not load the library: ${error.message}`;

        libraryMessage.classList.remove("hidden");

    } finally {
        refreshLibraryButton.disabled = false;
    }
}

async function uploadVideo() {
    const file = videoInput.files[0];

    if (!file) {
        throw new Error("Please select a video first.");
    }

    const formData = new FormData();
    formData.append("file", file);

    return apiRequest("/api/video/upload", {
        method: "POST",
        body: formData
    });
}

async function ingestVideo(videoId) {
    return apiRequest(
        `/api/video/ingest/${videoId}`,
        { method: "POST" }
    );
}

async function transcribeVideo(videoId) {
    return apiRequest(
        `/api/video/transcribe/${videoId}`,
        { method: "POST" }
    );
}

async function chunkVideo(videoId) {
    return apiRequest(
        `/api/video/chunk/${videoId}`,
        { method: "POST" }
    );
}

async function indexVideo(videoId) {
    return apiRequest(
        `/api/video/index/${videoId}`,
        { method: "POST" }
    );
}

async function runProcessingPipeline(videoId) {
    showMessage("Extracting audio from video...");
    const ingestResult = await ingestVideo(videoId);

    showMessage("Transcribing video with Whisper...");
    await transcribeVideo(videoId);

    showMessage("Creating transcript chunks...");
    await chunkVideo(videoId);

    showMessage("Generating embeddings and building FAISS index...");
    const indexResult = await indexVideo(videoId);

    return { ingestResult, indexResult };
}

async function processNewUpload() {
    if (isProcessing) return;

    isProcessing = true;
    processButton.disabled = true;
    processSelectedButton.disabled = true;

    setStatus("Processing...", "busy");

    let uploadedVideoId = null;

    try {
        showMessage("Uploading video...");

        const uploadResult = await uploadVideo();
        uploadedVideoId = uploadResult.video_id;

        // Duplicate uploads must not run the processing pipeline.
        if (uploadResult.duplicate === true) {
            currentVideoId = uploadResult.video_id;

            await loadLibrary();

            const message =
                `${uploadResult.filename || "This video"} already exists in your library. ` +
                "No duplicate record was created.";

            showMessage(message, "error");
            setStatus("Duplicate detected", "error");

            videoInput.value = "";
            fileName.textContent = "No video selected";

            return;
        }

        currentVideoId = uploadedVideoId;

        const { ingestResult, indexResult } =
            await runProcessingPipeline(uploadedVideoId);

        displayProcessedVideo(
            uploadedVideoId,
            uploadResult.filename || videoInput.files[0]?.name || "Video",
            ingestResult.duration_seconds
        );

        showMessage(
            `Video processed successfully. ${indexResult.faiss_vectors} vectors indexed.`,
            "success"
        );

        setStatus("Ready");

        videoInput.value = "";
        fileName.textContent = "No video selected";

        await loadLibrary();

    } catch (error) {
        console.error(error);

        showMessage(error.message, "error");
        setStatus("Error", "error");

        if (uploadedVideoId) {
            await loadLibrary();
        }

    } finally {
        isProcessing = false;
        processButton.disabled = !videoInput.files[0];
        processSelectedButton.disabled = false;
    }
}

function displayProcessedVideo(videoId, filename, duration) {
    showSelectedVideo({
        video_id: videoId,
        filename,
        duration,
        status: READY_STATUS
    });
}

async function processSelectedVideo() {
    if (isProcessing || !currentVideoId) return;

    isProcessing = true;

    processSelectedButton.disabled = true;
    processButton.disabled = true;

    try {
        const videoId = currentVideoId;

        showMessage("Processing selected video...");
        setStatus("Processing...", "busy");

        const { ingestResult, indexResult } =
            await runProcessingPipeline(videoId);

        displayProcessedVideo(
            videoId,
            videoFilenameElement.textContent,
            ingestResult.duration_seconds
        );

        showMessage(
            `Video processed successfully. ${indexResult.faiss_vectors} vectors indexed.`,
            "success"
        );

        setStatus("Ready");

        await loadLibrary();

    } catch (error) {
        console.error(error);

        showMessage(error.message, "error");
        setStatus("Error", "error");

    } finally {
        isProcessing = false;
        processSelectedButton.disabled = false;
        processButton.disabled = !videoInput.files[0];
    }
}

async function askQuestion() {
    const question = questionInput.value.trim();

    if (!currentVideoId || !question) {
        showMessage("Select an indexed video and enter a question.", "error");
        return;
    }

    if (askButton.disabled) return;

    // Show the user's message and clear the input immediately.
    questionInput.value = "";
    hideMessage();

    addChatMessage("user", question);

    const assistantMessage = addChatMessage("assistant", "Thinking...");

    askButton.disabled = true;
    setStatus("Generating answer...", "busy");

    // The old single-answer and shared-source panels are no longer used.
    if (answerCard) answerCard.classList.add("hidden");
    if (sourcesCard) sourcesCard.classList.add("hidden");
    if (sourcesElement) sourcesElement.replaceChildren();

    try {
        const result = await apiRequest(
            `/api/video/chat/${encodeURIComponent(currentVideoId)}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ question })
            }
        );

        assistantMessage.contentElement.textContent =
            result.answer || "No answer returned.";

        if (result.source) {
            addSourceToMessage(
                assistantMessage.messageElement,
                result.source
            );
        }

        if (chatContent) {
            chatContent.scrollTop = chatContent.scrollHeight;
        }

        setStatus("Ready");

    } catch (error) {
        console.error(error);

        assistantMessage.contentElement.textContent =
            `Sorry, I couldn't answer that question: ${error.message}`;

        setStatus("Error", "error");

    } finally {
        askButton.disabled = false;
        questionInput.focus();
    }
}

// ==========================================================
// UI EVENT LISTENERS
// ==========================================================

videoInput.addEventListener("change", () => {
    const file = videoInput.files[0];

    fileName.textContent = file ? file.name : "No video selected";
    processButton.disabled = !file || isProcessing;

    hideMessage();
});

processButton.addEventListener("click", processNewUpload);

processSelectedButton.addEventListener(
    "click",
    processSelectedVideo
);

refreshLibraryButton.addEventListener("click", loadLibrary);

askButton.addEventListener("click", askQuestion);

questionInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        askQuestion();
    }
});

// Load the existing library when the page opens.
loadLibrary();
