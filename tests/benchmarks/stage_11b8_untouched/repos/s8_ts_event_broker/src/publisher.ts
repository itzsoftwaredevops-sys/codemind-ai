export interface BrokerEnvelope {
  topic: string;
  payload: string;
}

// Shared identifier `dispatch` in queue publishing context
export function dispatch(envelope: BrokerEnvelope): { queued: boolean; topic: string } {
  return { queued: envelope.topic.length > 0, topic: envelope.topic };
}
