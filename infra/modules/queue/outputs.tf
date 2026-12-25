output "queue_url" {
  value = aws_sqs_queue.events.url
}

output "dlq_name" {
  value = aws_sqs_queue.dlq.name
}
