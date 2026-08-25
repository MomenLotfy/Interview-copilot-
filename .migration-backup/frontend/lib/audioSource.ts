/**
 * AudioSource abstraction:
 * MicrophoneSource | SystemAudioSource
 */

export type AudioSourceKind = "microphone" | "system";

export function isSystemAudioSupported(): boolean {
  return (
    typeof navigator !== "undefined" &&
    typeof navigator.mediaDevices !== "undefined" &&
    typeof navigator.mediaDevices.getDisplayMedia === "function"
  );
}

export async function getMicrophoneStream(): Promise<MediaStream> {
  if (
    typeof navigator === "undefined" ||
    !navigator.mediaDevices?.getUserMedia
  ) {
    throw new Error(
      "Microphone access isn't supported in this browser."
    );
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });

    const audioTracks = stream.getAudioTracks();

    console.log("[Copilot] microphone stream:", {
      active: stream.active,
      audioTracks: audioTracks.length,
      tracks: audioTracks.map((track) => ({
        label: track.label,
        enabled: track.enabled,
        muted: track.muted,
        readyState: track.readyState,
      })),
    });

    if (audioTracks.length === 0) {
      stream.getTracks().forEach((track) => track.stop());

      throw new Error(
        "Microphone access succeeded but no audio track was returned."
      );
    }

    return stream;
  } catch (error) {
    if (
      error instanceof Error &&
      error.message.includes("Microphone access succeeded")
    ) {
      throw error;
    }

    throw new Error(
      "Couldn't access the microphone. Check your browser's permission for this site."
    );
  }
}

/**
 * Capture browser tab/system audio.
 *
 * Chrome/Edge generally work best with tab audio.
 * The user must explicitly enable "Share audio" in the browser dialog.
 */
export async function getSystemAudioStream(): Promise<MediaStream> {
  if (!isSystemAudioSupported()) {
    throw new Error(
      "This browser doesn't support system/tab audio capture. Try Chrome or Edge."
    );
  }

  let displayStream: MediaStream;

  try {
    displayStream = await navigator.mediaDevices.getDisplayMedia({
      video: true,
      audio: true,
    });
  } catch (error) {
    console.error("[Copilot] getDisplayMedia failed:", error);

    throw new Error(
      "System audio sharing was cancelled or denied."
    );
  }

  const audioTracks = displayStream.getAudioTracks();
  const videoTracks = displayStream.getVideoTracks();

  console.log("[Copilot] display stream:", {
    audioTracks: audioTracks.length,
    videoTracks: videoTracks.length,
    audioTrackStates: audioTracks.map((track) => ({
      label: track.label,
      enabled: track.enabled,
      muted: track.muted,
      readyState: track.readyState,
    })),
  });

  if (audioTracks.length === 0) {
    displayStream.getTracks().forEach((track) => track.stop());

    throw new Error(
      "No audio was shared. When Chrome asks what to share, select a browser tab and make sure 'Share audio' is enabled."
    );
  }

  const liveAudioTracks = audioTracks.filter(
    (track) =>
      track.readyState === "live" &&
      track.enabled
  );

  if (liveAudioTracks.length === 0) {
    displayStream.getTracks().forEach((track) => track.stop());

    throw new Error(
      "The shared audio track isn't active. Please try sharing the tab again and enable 'Share audio'."
    );
  }

  /*
   * We don't need video after obtaining the audio track.
   */
  videoTracks.forEach((track) => {
    track.stop();
  });

  const audioOnlyStream = new MediaStream(liveAudioTracks);

  console.log("[Copilot] audio-only stream created:", {
    active: audioOnlyStream.active,
    tracks: audioOnlyStream.getAudioTracks().length,
  });

  return audioOnlyStream;
}

export async function getAudioStream(
  kind: AudioSourceKind
): Promise<MediaStream> {
  if (kind === "system") {
    return getSystemAudioStream();
  }

  return getMicrophoneStream();
}
