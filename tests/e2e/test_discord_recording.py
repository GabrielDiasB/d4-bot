"""Opt-in DAVE reception spike; use a dedicated test bot and consenting speakers."""

import array
import asyncio
import io
import os
import threading
import time
import wave

import pytest

pytestmark = pytest.mark.discord_e2e


@pytest.mark.skipif(os.getenv("D4_DISCORD_E2E") != "1", reason="Discord E2E is opt-in")
def test_dave_two_simultaneous_speakers_requires_real_transport_validation() -> None:
    import discord
    import keyring

    required = (
        "D4_E2E_GUILD_ID",
        "D4_E2E_CHANNEL_ID",
        "D4_E2E_SPEAKER_1_ID",
        "D4_E2E_SPEAKER_2_ID",
        "D4_E2E_KEYRING_KEY",
    )
    missing = [name for name in required if not os.environ.get(name)]
    assert not missing, f"Missing test configuration: {', '.join(missing)}"
    guild_id = int(os.environ["D4_E2E_GUILD_ID"])
    channel_id = int(os.environ["D4_E2E_CHANNEL_ID"])
    speaker_1 = int(os.environ["D4_E2E_SPEAKER_1_ID"])
    speaker_2 = int(os.environ["D4_E2E_SPEAKER_2_ID"])
    speakers = {speaker_1, speaker_2}
    assert len(speakers) == 2, "Two distinct test speakers are required"
    token = keyring.get_password("d4-bot", os.environ["D4_E2E_KEYRING_KEY"])
    assert token, "Test bot token not found in the OS keyring"

    class MeasureSink(discord.sinks.Sink):
        __sink_listeners__ = ()

        def __init__(self):
            super().__init__()
            self.lock = threading.Lock()
            self.chunks = {user_id: [] for user_id in speakers}

        def is_opus(self):
            return False

        def walk_children(self):
            return iter(())

        def write(self, data, user):
            user_id = getattr(user, "id", None)
            if user_id in speakers and data.pcm:
                with self.lock:
                    self.chunks[user_id].append((time.monotonic(), bytes(data.pcm)))

        def cleanup(self):
            self.finished = True

    async def run_spike():
        intents = discord.Intents.none()
        intents.guilds = True
        intents.voice_states = True
        client = discord.Client(intents=intents)
        sink = MeasureSink()
        completed = asyncio.Event()
        failures = []
        running = False

        @client.event
        async def on_ready():
            nonlocal running
            if running or completed.is_set():
                return
            running = True
            voice = None
            try:
                guild = client.get_guild(guild_id)
                assert guild is not None, "Bot is not connected to the test server"
                channel = guild.get_channel(channel_id)
                assert isinstance(channel, discord.VoiceChannel), "Test voice channel not found"
                voice = await channel.connect(timeout=20)
                assert voice.is_connected(), "Bot did not join the voice channel"
                for _ in range(100):
                    session = voice._connection.dave_session
                    if session is not None and session.ready:
                        break
                    await asyncio.sleep(0.1)
                session = voice._connection.dave_session
                assert session is not None and session.ready, "DAVE session is not ready"
                assert voice._connection.dave_protocol_version > 0, "DAVE is not enabled"
                voice.start_recording(sink)
                print(
                    "FASE 1: só participante 1 fala; participante 2 fica em silêncio.", flush=True
                )
                start_1 = time.monotonic()
                await asyncio.sleep(22)
                print(
                    "FASE 2: só participante 2 fala; participante 1 fica em silêncio.", flush=True
                )
                start_2 = time.monotonic()
                await asyncio.sleep(22)
                print("FASE 3: os dois participantes falam simultaneamente.", flush=True)
                start_both = time.monotonic()
                await asyncio.sleep(22)
                end_both = time.monotonic()
                voice.stop_recording()
                with sink.lock:
                    observed = {user_id: tuple(chunks) for user_id, chunks in sink.chunks.items()}

                def active_chunks(user_id, start, end):
                    active = []
                    for timestamp, pcm in observed[user_id]:
                        samples = array.array("h")
                        samples.frombytes(pcm[: len(pcm) - len(pcm) % 2])
                        if start <= timestamp < end and samples and max(map(abs, samples)) >= 150:
                            active.append((timestamp, pcm))
                    return active

                first_solo = active_chunks(speaker_1, start_1 + 8, start_2)
                second_solo = active_chunks(speaker_2, start_2 + 8, start_both)
                first_while_second_solo = active_chunks(speaker_1, start_2 + 8, start_both)
                second_while_first_solo = active_chunks(speaker_2, start_1 + 8, start_2)
                first_overlap = active_chunks(speaker_1, start_both + 8, end_both)
                second_overlap = active_chunks(speaker_2, start_both + 8, end_both)
                first_solo_count = len(first_solo)
                second_solo_count = len(second_solo)
                first_quiet_count = len(first_while_second_solo)
                second_quiet_count = len(second_while_first_solo)
                first_overlap_count = len(first_overlap)
                second_overlap_count = len(second_overlap)
                print(
                    "Pacotes ativos por fase: "
                    f"solo1={first_solo_count}, quieto2={second_quiet_count}, "
                    f"solo2={second_solo_count}, quieto1={first_quiet_count}, "
                    f"ambos1={first_overlap_count}, ambos2={second_overlap_count}",
                    flush=True,
                )
                assert first_solo_count >= 10 and second_solo_count >= 10, "Solo audio missing"
                assert second_quiet_count <= max(5, first_solo_count // 4), (
                    "Activity in participant 2 track during participant 1 solo"
                )
                assert first_quiet_count <= max(5, second_solo_count // 4), (
                    "Activity in participant 1 track during participant 2 solo"
                )
                assert first_overlap_count >= 10 and second_overlap_count >= 10, (
                    "Overlapping audio missing"
                )
                assert any(
                    abs(a - b) <= 0.2 for a, _ in first_overlap for b, _ in second_overlap
                ), "No overlapping audio packets were observed"
                for participant in (speaker_1, speaker_2):
                    pcm = b"".join(chunk for _, chunk in observed[participant])
                    pcm_length = len(pcm)
                    assert pcm_length > 0 and pcm_length % 4 == 0, "Invalid stereo PCM"
                    output = io.BytesIO()
                    with wave.open(output, "wb") as wav:
                        wav.setnchannels(2)
                        wav.setsampwidth(2)
                        wav.setframerate(48000)
                        wav.writeframes(pcm)
                    output.seek(0)
                    with wave.open(output, "rb") as wav:
                        assert wav.getnframes() > 0 and wav.getframerate() == 48000
            except Exception as error:
                failures.append(error)
            finally:
                if voice is not None:
                    try:
                        await voice.disconnect(force=True)
                        assert not voice.is_connected(), "Bot did not leave the voice channel"
                    except Exception as error:
                        failures.append(error)
                completed.set()
                await client.close()

        try:
            await asyncio.wait_for(client.start(token), timeout=120)
        except Exception as error:
            if failures:
                raise failures[0] from None
            if not (
                completed.is_set()
                and isinstance(error, RuntimeError)
                and str(error) == "Session is closed"
            ):
                raise
        finally:
            if not client.is_closed():
                await client.close()
        assert completed.is_set(), "Discord gateway did not become ready"
        if failures:
            raise failures[0]

    asyncio.run(run_spike())
