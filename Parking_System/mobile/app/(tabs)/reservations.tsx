import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, RefreshControl, SectionList, Text, View } from "react-native";

import { api } from "../../src/api";
import { money, range } from "../../src/format";
import type { Reservation } from "../../src/types";
import { Badge, Body, Card, ErrorText, Loading, Screen, useTheme } from "../../src/ui";

const ACTIVE = new Set(["CONFIRMED", "CHECKED_IN"]);

export default function Reservations() {
  const t = useTheme();
  const [items, setItems] = useState<Reservation[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setItems(await api.reservations());
      setError(null);
    } catch (e: any) {
      setError(e.message);
    }
  }, []);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  if (items === null && !error) return <Loading />;

  const upcoming = (items ?? []).filter((r) => ACTIVE.has(r.status)).sort((a, b) => a.start_at.localeCompare(b.start_at));
  const past = (items ?? []).filter((r) => !ACTIVE.has(r.status));
  const sections = [
    ...(upcoming.length ? [{ title: "Upcoming & active", data: upcoming }] : []),
    ...(past.length ? [{ title: "Past", data: past }] : []),
  ];

  return (
    <Screen>
      <SectionList
        sections={sections}
        keyExtractor={(r) => String(r.id)}
        contentContainerStyle={{ padding: 16 }}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />
        }
        ListHeaderComponent={<ErrorText message={error} />}
        ListEmptyComponent={error ? undefined : <Body muted>No reservations yet. Find a lot to book a spot.</Body>}
        renderSectionHeader={({ section }) => (
          <Text style={{ color: t.muted, fontWeight: "700", marginBottom: 8, marginTop: 4 }}>{section.title}</Text>
        )}
        renderItem={({ item: r }) => (
          <Pressable onPress={() => router.push(`/reservation/${r.id}`)}>
            <Card>
              <View style={{ flexDirection: "row", justifyContent: "space-between", marginBottom: 6 }}>
                <Text style={{ color: t.text, fontSize: 16, fontWeight: "700", flex: 1 }}>{r.lot.name}</Text>
                <Badge status={r.status} />
              </View>
              <Body>{r.floor.name} · Spot {r.spot.code} · {r.vehicle.plate}</Body>
              <Body muted style={{ marginTop: 2 }}>{range(r.start_at, r.end_at)}</Body>
              {r.session?.fee_cents != null && <Body muted style={{ marginTop: 2 }}>Paid {money(r.session.fee_cents)}</Body>}
              {r.session?.running_fee_cents != null && (
                <Body muted style={{ marginTop: 2 }}>Running fee {money(r.session.running_fee_cents)}</Body>
              )}
            </Card>
          </Pressable>
        )}
      />
    </Screen>
  );
}
