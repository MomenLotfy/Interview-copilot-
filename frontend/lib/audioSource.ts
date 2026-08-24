/**
 * AudioSource abstraction: MicrophoneSource | SystemAudioSource.
 *
 * Kept as plain functions (not classes) since each just needs to return a
 * MediaStream — there's no persistent state worth wrapping in an object here.
 * The persistent state (which source is active, the live stream) lives in
 * useAudioSource, which is the thing that actually needs React lifecycle.
 */

export type AudioSourceKind = "microphone" | "system";

export function isSystemAudioSupported(): boolean {
  return typeof navigator !== "undefined" && !!navigator.mediaDevices?.getDisplayMedia;
}

export async function getMicrophoneStream(): Promise<MediaStream> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    throw new Error("Microphone access isn't supported in this browser.");
  }
  try {
    return await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    throw new Error("Couldn't access the microphone. Check your browser's permission for this site.");
  }
}

/**
 * Captures system/tab audio via getDisplayMedia. Browser support for this is
 * inconsistent by design (it's a privacy-sensitive API):
 *   - Chrome/Edge on most platforms: can share a browser tab's audio reliably;
 *     whole-system audio sharing support varies by OS.
 *   - Firefox: no audio capture via getDisplayMedia at all, as of this writing.
 *   - Safari: no getDisplayMedia audio support.
 * Rather than special-casing every browser/OS combination (explicitly out of
 * scope — no OS-specific hacks in the MVP), this asks for both video and audio
 * (some browsers silently drop an audio-only display prompt), verifies an
 * audio track actually came back, and fails with a clear, actionable message
 * if not — the caller (AudioSourceSelector) falls back to offering the
 * microphone instead.
 */
export async function getSystemAudioStream(): Promise<MediaStream> {
  if (!isSystemAudioSupported()) {
    throw new Error(
      "This browser doesn't support system/tab audio capture. Try Chrome or Edge, or use the microphone instead."
    );
  }

  let displayStream: MediaStream;
  try {
    displayStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });
  } catch {
    throw new Error("System audio sharing was cancelled or denied.");
  }

  const audioTracks = displayStream.getAudioTracks();
  const videoTracks = displayStream.getVideoTracks();

  if (audioTracks.length === 0) {
    videoTracks.forEach((track) => track.stop());
    throw new Error(
      "No audio was shared. Some browsers/OSes only support sharing a specific tab's audio, not the whole " +
        "system — try again and make sure to check the 'share audio' option, or use the microphone instead."
    );
  }

  // We only need audio — stop the video track immediately so the browser's
  // screen-share indicator can drop as soon as possible and we're not
  // capturing more than we use.
  videoTracks.forEach((track) => track.stop());

  return new MediaStream(audioTracks);
}

export async function getAudioStream(kind: AudioSourceKind): Promise<MediaStream> {
  return kind === "system" ? getSystemAudioStream() : getMicrophoneStream();
}
