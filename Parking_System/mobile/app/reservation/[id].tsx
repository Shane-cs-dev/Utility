import { useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { Alert, Platform, ScrollView, Text, View } from "react-native";

import { api } from "../../src/api";
import { dayOf, money, SIZE_LABEL, timeOf } from "../../src/format";
import type { Reservation } from "../../src/types";
import { Badge, Body, Button, Card, ErrorText, Label, Loading, Screen, useTheme } from "../../src/ui";

function Row({ label, value }: { label: string; value: string }) {
  const t = useTheme();
  return (
    <View style={{ flexDirection: "row", justifyContent: "space-between", paddingVertical: 6 }}>
      <Text style={{ color: t.muted, fontSize: 15 }}>{label}</Text>
      <Text style={{ color: t.text, fontSize: 15, fontWeight: "600", flexShrink: 1, textAlign: "right" }}>{value}</Text>
    </View>
  );
}

export default function ReservationDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const t = useTheme();
  const [r, setR] = useState<Reservation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);

  const load = useCallback(async () => {
    try {
      setR(await api.reservation(Number(id)));
      setError(null);
    } catch (e: any) {
      setError(e.message);
    }
  }, [id]);

  useEffect(() => {
    void load();
    const timer = setInterval(load, 30_000); // keep status and running fee fresh
    return () => clearInterval(timer);
  }, [load]);

  async function doCancel() {
    setCancelling(true);
    try {
      setR(await api.cancel(Number(id)));
    } catch (e: any) {
      setError(e.message);
    } finally {
      setCancelling(false);
    }
  }

  function confirmCancel() {
    // Alert buttons are a no-op in the browser, so use the native confirm dialog there.
    if (Platform.OS === "web") {
      if (globalThis.confirm?.("Cancel this reservation? Your spot will be released.")) void doCancel();
      return;
    }
    Alert.alert("Cancel reservation?", "Your spot will be released.", [
      { text: "Keep it", style: "cancel" },
      { text: "Cancel reservation", style: "destructive", onPress: () => void doCancel() },
    ]);
  }

  if (!r) {
    return error ? (
      <Screen style={{ padding: 16 }}>
        <ErrorText message={error} />
      </Screen>
    ) : (
      <Loading />
    );
  }

  const canCancel = r.status === "CONFIRMED" && new Date(r.start_at).getTime() > Date.now();
  const s = r.session;

  return (
    <Screen>
      <ScrollView contentContainerStyle={{ padding: 16 }}>
        <Card style={{ alignItems: "center", paddingVertical: 24 }}>
          <Badge status={r.status} />
          <Text style={{ color: t.text, fontSize: 40, fontWeight: "800", marginTop: 10 }}>{r.spot.code}</Text>
          <Body muted>
            {r.floor.name} · {r.lot.name}
          </Body>
          {r.status === "CONFIRMED" && (
            <Body muted style={{ marginTop: 8, textAlign: "center" }}>
              Drive up to the gate. Your plate {r.vehicle.plate} checks you in.
            </Body>
          )}
        </Card>

        <Card>
          <Label>Booking</Label>
          <Row label="Date" value={dayOf(r.start_at)} />
          <Row label="Time" value={`${timeOf(r.start_at)} – ${timeOf(r.end_at)}`} />
          <Row label="Vehicle" value={r.vehicle.plate} />
          <Row label="Spot" value={`${SIZE_LABEL[r.spot.size]}${r.spot.has_charger ? " · EV charger" : ""}`} />
          <Row label="Address" value={r.lot.address || "—"} />
        </Card>

        {s && (
          <Card>
            <Label>Parking session</Label>
            <Row label="Checked in" value={timeOf(s.check_in_at)} />
            {s.check_out_at ? (
              <>
                <Row label="Checked out" value={timeOf(s.check_out_at)} />
                <Row label="Fee" value={money(s.fee_cents)} />
              </>
            ) : (
              <Row label="Fee so far" value={money(s.running_fee_cents)} />
            )}
            <Row label="Rate" value={`${money(s.hourly_rate_cents)}/h`} />
          </Card>
        )}

        <ErrorText message={error} />
        {canCancel && <Button title="Cancel reservation" variant="danger" onPress={confirmCancel} loading={cancelling} />}
      </ScrollView>
    </Screen>
  );
}
