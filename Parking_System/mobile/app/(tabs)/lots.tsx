import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { FlatList, Pressable, RefreshControl, Text, View } from "react-native";

import { api } from "../../src/api";
import { hours, money } from "../../src/format";
import type { LotSummary } from "../../src/types";
import { Body, Card, ErrorText, Loading, Screen, useTheme } from "../../src/ui";

export default function Lots() {
  const t = useTheme();
  const [lots, setLots] = useState<LotSummary[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setLots(await api.lots());
      setError(null);
    } catch (e: any) {
      setError(e.message);
    }
  }, []);

  useFocusEffect(useCallback(() => { void load(); }, [load]));

  if (lots === null && !error) return <Loading />;

  return (
    <Screen>
      <FlatList
        data={lots ?? []}
        keyExtractor={(l) => String(l.id)}
        contentContainerStyle={{ padding: 16 }}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />
        }
        ListHeaderComponent={<ErrorText message={error} />}
        ListEmptyComponent={error ? undefined : <Body muted>No parking lots registered yet.</Body>}
        renderItem={({ item }) => {
          const full = item.free_next_hour === 0;
          return (
            <Pressable onPress={() => router.push(`/lot/${item.id}`)}>
              <Card>
                <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" }}>
                  <View style={{ flex: 1, paddingRight: 12 }}>
                    <Text style={{ color: t.text, fontSize: 17, fontWeight: "700" }}>{item.name}</Text>
                    <Body muted>{item.address}</Body>
                    <Body muted style={{ marginTop: 4, fontSize: 13 }}>
                      {hours(item)} · from {money(item.rate_medium_cents)}/h
                    </Body>
                  </View>
                  <View style={{ alignItems: "flex-end" }}>
                    <Text style={{ color: full ? t.busy : t.free, fontSize: 26, fontWeight: "800" }}>
                      {item.free_next_hour}
                    </Text>
                    <Body muted style={{ fontSize: 12 }}>of {item.total_spots} free</Body>
                  </View>
                </View>
                <Body muted style={{ marginTop: 10, fontSize: 13 }}>
                  Small {item.free_by_size.SMALL} · Standard {item.free_by_size.MEDIUM} · Large {item.free_by_size.LARGE}
                </Body>
              </Card>
            </Pressable>
          );
        }}
      />
    </Screen>
  );
}
