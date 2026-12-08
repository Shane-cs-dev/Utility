import { router, Stack, useLocalSearchParams } from "expo-router";
import { useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";

import { api } from "../../src/api";
import { useAuth } from "../../src/auth";
import { dayOf, hours, money, rateFor, SIZE_LABEL, timeOf } from "../../src/format";
import type { Availability, Lot, Spot } from "../../src/types";
import { Body, Button, Card, Chip, ErrorText, Label, Loading, Screen, useTheme } from "../../src/ui";

const STEP_MIN = 15;
const DURATIONS = [1, 2, 3, 4, 8];

function nextSlot(): Date {
  const d = new Date();
  d.setSeconds(0, 0);
  d.setMinutes(Math.ceil((d.getMinutes() + 1) / STEP_MIN) * STEP_MIN);
  return d;
}

function startOfDay(offset: number): Date {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + offset);
  return d;
}

export default function LotDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const lotId = Number(id);
  const { user } = useAuth();
  const t = useTheme();

  const [lot, setLot] = useState<Lot | null>(null);
  const [vehicleId, setVehicleId] = useState<number | null>(user?.vehicles[0]?.id ?? null);
  const [dayOffset, setDayOffset] = useState(0);
  const [minutes, setMinutes] = useState(() => {
    const s = nextSlot();
    // nextSlot() can roll past midnight; then start tomorrow at 00:00.
    return s.getDate() === new Date().getDate() ? s.getHours() * 60 + s.getMinutes() : 0;
  });
  const [duration, setDuration] = useState(2);
  const [avail, setAvail] = useState<Availability | null>(null);
  const [selected, setSelected] = useState<Spot | null>(null);
  const [loadingAvail, setLoadingAvail] = useState(false);
  const [booking, setBooking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const start = useMemo(() => {
    const d = startOfDay(dayOffset);
    d.setMinutes(minutes);
    return d;
  }, [dayOffset, minutes]);
  const startMs = start.getTime();
  const end = useMemo(() => new Date(startMs + duration * 3600_000), [startMs, duration]);
  const inPast = startMs < Date.now() - 60_000;

  useEffect(() => {
    api.lot(lotId).then(setLot).catch((e) => setError(e.message));
  }, [lotId]);

  useEffect(() => {
    if (!vehicleId || inPast) {
      setAvail(null);
      return;
    }
    let cancelled = false;
    setLoadingAvail(true);
    setSelected(null);
    api
      .availability(lotId, start, end, vehicleId)
      .then((a) => { if (!cancelled) { setAvail(a); setError(null); } })
      .catch((e) => { if (!cancelled) { setAvail(null); setError(e.message); } })
      .finally(() => { if (!cancelled) setLoadingAvail(false); });
    return () => { cancelled = true; };
    // start/end are derived from startMs and duration
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lotId, vehicleId, startMs, duration, inPast]);

  async function reserve() {
    if (!vehicleId) return;
    setBooking(true);
    setError(null);
    try {
      const r = await api.reserve({
        lot_id: lotId,
        vehicle_id: vehicleId,
        start_at: start.toISOString(),
        end_at: end.toISOString(),
        ...(selected ? { spot_id: selected.id } : {}),
      });
      router.replace(`/reservation/${r.id}`);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBooking(false);
    }
  }

  if (!lot && !error) return <Loading />;
  if (!user) return null;

  const estimate = lot && selected ? rateFor(lot, selected.size) * duration : null;
  const shift = (delta: number) => setMinutes((m) => Math.min(24 * 60 - STEP_MIN, Math.max(0, m + delta)));

  return (
    <Screen>
      <Stack.Screen options={{ title: lot?.name ?? "Reserve a spot" }} />
      <ScrollView contentContainerStyle={{ padding: 16, paddingBottom: 40 }}>
        {lot && (
          <Body muted style={{ marginBottom: 16 }}>
            {lot.address} · {hours(lot)} · Small {money(lot.rate_small_cents)} · Standard {money(lot.rate_medium_cents)} ·
            Large {money(lot.rate_large_cents)} per hour
          </Body>
        )}

        {user.vehicles.length > 1 && (
          <>
            <Label>Vehicle</Label>
            <View style={{ flexDirection: "row", flexWrap: "wrap", marginBottom: 8 }}>
              {user.vehicles.map((v) => (
                <Chip key={v.id} label={v.plate} selected={v.id === vehicleId} onPress={() => setVehicleId(v.id)} />
              ))}
            </View>
          </>
        )}

        <Label>Day</Label>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 8 }}>
          {Array.from({ length: 7 }, (_, i) => (
            <Chip
              key={i}
              label={i === 0 ? "Today" : i === 1 ? "Tomorrow" : dayOf(startOfDay(i))}
              selected={dayOffset === i}
              onPress={() => setDayOffset(i)}
            />
          ))}
        </ScrollView>

        <Label>Arrive at</Label>
        <View style={{ flexDirection: "row", alignItems: "center", marginBottom: 16 }}>
          <Button title="−" variant="secondary" onPress={() => shift(-STEP_MIN)} style={{ width: 52 }} />
          <Text style={{ color: t.text, fontSize: 22, fontWeight: "700", flex: 1, textAlign: "center" }}>
            {timeOf(start)}
          </Text>
          <Button title="+" variant="secondary" onPress={() => shift(STEP_MIN)} style={{ width: 52 }} />
        </View>

        <Label>For</Label>
        <View style={{ flexDirection: "row", flexWrap: "wrap", marginBottom: 4 }}>
          {DURATIONS.map((h) => (
            <Chip key={h} label={`${h}h`} selected={duration === h} onPress={() => setDuration(h)} />
          ))}
        </View>
        <Body muted style={{ marginBottom: 16 }}>
          {dayOf(start)}, {timeOf(start)} – {timeOf(end)}
          {end.getDate() !== start.getDate() ? " (next day)" : ""}
        </Body>

        {inPast && <ErrorText message="That start time has already passed." />}
        <ErrorText message={error} />

        {avail && (
          <>
            <Label>{loadingAvail ? "Checking…" : `${avail.total_free} spots free · tap one or let us pick`}</Label>
            {avail.floors.map(({ floor, spots }) => (
              <Card key={floor.id}>
                <Text style={{ color: t.text, fontWeight: "700", marginBottom: 10 }}>
                  {floor.name} <Text style={{ color: t.muted, fontWeight: "400" }}>· {spots.length} free</Text>
                </Text>
                <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
                  {spots.map((s) => {
                    const on = selected?.id === s.id;
                    return (
                      <Pressable
                        key={s.id}
                        onPress={() => setSelected(on ? null : s)}
                        style={{
                          width: 78,
                          paddingVertical: 8,
                          borderRadius: 8,
                          alignItems: "center",
                          backgroundColor: on ? t.primary : t.freeBg,
                          borderWidth: 1,
                          borderColor: on ? t.primary : t.free,
                        }}
                      >
                        <Text style={{ color: on ? t.onPrimary : t.text, fontWeight: "700", fontSize: 13 }}>{s.code}</Text>
                        <Text style={{ color: on ? t.onPrimary : t.muted, fontSize: 11 }}>
                          {SIZE_LABEL[s.size]}
                          {s.has_charger ? " ⚡" : ""}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>
              </Card>
            ))}
          </>
        )}

        <Button
          title={
            selected
              ? `Reserve ${selected.code}${estimate !== null ? ` · ~${money(estimate)}` : ""}`
              : "Reserve any free spot"
          }
          onPress={reserve}
          loading={booking}
          disabled={inPast || !vehicleId || (avail !== null && avail.total_free === 0)}
          style={{ marginTop: 8 }}
        />
        <Body muted style={{ marginTop: 10, fontSize: 13, textAlign: "center" }}>
          You're charged for the time you're parked. Arrive within 15 minutes of your start time or the booking expires.
        </Body>
      </ScrollView>
    </Screen>
  );
}
