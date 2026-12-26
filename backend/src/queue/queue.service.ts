import {
  DeleteMessageCommand,
  ReceiveMessageCommand,
  SendMessageCommand,
  SQSClient,
  type ReceiveMessageCommandOutput,
} from '@aws-sdk/client-sqs';
import { Injectable, Logger, OnModuleDestroy, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

interface QueueMessage {
  type?: string;
  payload?: Record<string, unknown>;
}

@Injectable()
export class QueueService implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(QueueService.name);
  private client?: SQSClient;
  private running = false;

  constructor(private readonly config: ConfigService) {}

  private get queueUrl(): string | undefined {
    return this.config.get<string>('SQS_QUEUE_URL') || undefined;
  }

  private sqs(): SQSClient {
    this.client ??= new SQSClient({
      region: this.config.get<string>('AWS_REGION') ?? 'us-east-1',
    });
    return this.client;
  }

  async publish(type: string, payload: Record<string, unknown>): Promise<void> {
    const queueUrl = this.queueUrl;
    if (!queueUrl) return;

    try {
      await this.sqs().send(
        new SendMessageCommand({
          QueueUrl: queueUrl,
          MessageBody: JSON.stringify({ type, payload, at: new Date().toISOString() }),
        }),
      );
    } catch (error) {
      this.logger.error(
        'Failed to publish SQS message',
        error instanceof Error ? error.stack : String(error),
      );
    }
  }

  onModuleInit(): void {
    if (!this.queueUrl) return;
    this.running = true;
    void this.poll();
  }

  onModuleDestroy(): void {
    this.running = false;
  }

  private async poll(): Promise<void> {
    while (this.running) {
      const queueUrl = this.queueUrl;
      if (!queueUrl) return;

      let messages: ReceiveMessageCommandOutput['Messages'];
      try {
        const result = await this.sqs().send(
          new ReceiveMessageCommand({
            QueueUrl: queueUrl,
            MaxNumberOfMessages: 5,
            WaitTimeSeconds: 20,
          }),
        );
        messages = result.Messages ?? [];
      } catch (error) {
        this.logger.error(
          'Failed to receive SQS messages',
          error instanceof Error ? error.stack : String(error),
        );
        await new Promise((resolve) => setTimeout(resolve, 5000));
        continue;
      }

      for (const message of messages) {
        try {
          const parsed = JSON.parse(message.Body ?? '') as QueueMessage;
          this.handle(parsed);
          if (!message.ReceiptHandle) throw new Error('Received SQS message has no receipt handle');
          await this.sqs().send(
            new DeleteMessageCommand({
              QueueUrl: queueUrl,
              ReceiptHandle: message.ReceiptHandle,
            }),
          );
        } catch (error) {
          this.logger.error(
            'Failed to process SQS message',
            error instanceof Error ? error.stack : String(error),
          );
        }
      }
    }
  }

  private handle(msg: QueueMessage): void {
    if (msg.type === 'order.requested') {
      this.logger.log(`order.requested: ${JSON.stringify(msg.payload)}`);
    }
  }
}
