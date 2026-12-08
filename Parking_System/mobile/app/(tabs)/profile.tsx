import { useState } from "react";
import { ScrollView, Switch, Text, View } from "react-native";

import { api } from "../../src/api";
import { useAuth } from "../../src/auth";
import { VEHICLE_LABEL } from "../../src/format";
import type { VehicleType } from "../../src/types";
import { Body, Button, Card, Chip, ErrorText, Input, Label, Screen, useTheme } from "../../src/ui";

const TYPES: VehicleType[] = ["CAR", "MOTORCYCLE", "LARGE"];

export default function Profile() {
  const { user, signOut, refreshUser } = useAuth();
  const t = useTheme();
  const [adding, setAdding] = useState(false);
  const [plate, setPlate] = useState("");
  const [vehicleType, setVehicleType] = useState<VehicleType>("CAR");
  const [isEv, setIsEv] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!user) return null;

  async function addVehicle() {
    setSaving(true);
    setError(null);
    try {
      await api.addVehicle({ plate, vehicle_type: vehicleType, is_ev: isEv });
      await refreshUser();
      setAdding(false);
      setPlate("");
      setIsEv(false);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <Screen>
      <ScrollView contentContainerStyle={{ padding: 16 }} keyboardShouldPersistTaps="handled">
        <Card>
          <Text style={{ color: t.text, fontSize: 20, fontWeight: "700" }}>{user.name}</Text>
          <Body muted>{user.phone}</Body>
        </Card>

        <Label>Vehicles</Label>
        {user.vehicles.map((v) => (
          <Card key={v.id} style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
            <Text style={{ color: t.text, fontSize: 18, fontWeight: "800", letterSpacing: 1 }}>{v.plate}</Text>
            <Body muted>{VEHICLE_LABEL[v.vehicle_type]}{v.is_ev ? " · EV" : ""}</Body>
          </Card>
        ))}

        {adding ? (
          <Card>
            <Input
              label="License plate"
              value={plate}
              onChangeText={(x) => setPlate(x.toUpperCase())}
              autoCapitalize="characters"
              autoCorrect={false}
            />
            <View style={{ flexDirection: "row", flexWrap: "wrap", marginBottom: 8 }}>
              {TYPES.map((vt) => (
                <Chip key={vt} label={VEHICLE_LABEL[vt]} selected={vt === vehicleType} onPress={() => setVehicleType(vt)} />
              ))}
            </View>
            <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <Body>Electric vehicle</Body>
              <Switch value={isEv} onValueChange={setIsEv} />
            </View>
            <ErrorText message={error} />
            <Button title="Add vehicle" onPress={addVehicle} loading={saving} disabled={!plate} />
            <Button title="Cancel" variant="secondary" onPress={() => setAdding(false)} style={{ marginTop: 8 }} />
          </Card>
        ) : (
          <Button title="Add another vehicle" variant="secondary" onPress={() => setAdding(true)} />
        )}

        <Button title="Sign out" variant="danger" onPress={signOut} style={{ marginTop: 24 }} />
      </ScrollView>
    </Screen>
  );
}
