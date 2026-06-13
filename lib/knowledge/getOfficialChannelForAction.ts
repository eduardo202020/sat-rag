import channelsData from "../../app/data/canales-sat.json";

import type { OfficialChannel } from "./types";

const channels = channelsData as OfficialChannel[];

export function getOfficialChannelForAction(action: string): OfficialChannel | null {
  return channels.find((channel) => channel.recommended_for_actions.includes(action)) ?? null;
}
