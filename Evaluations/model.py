from deepeval.models import OllamaModel
from deepeval.metrics import TaskCompletionMetric

eval_model = OllamaModel(
    model="qwen2",
    base_url="http://localhost:11434",
    temperature=0,
)