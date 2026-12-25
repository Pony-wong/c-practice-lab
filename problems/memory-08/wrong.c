#include <stdio.h>
#include <stdlib.h>

struct Node {
    int data;
    struct Node *next;
};

struct Node *append(struct Node *head, int x) {
    struct Node *node = malloc(sizeof(struct Node));
    node->data = x;
    node->next = NULL;
    if (head == NULL) {
        return node;
    }
    struct Node *p = head;
    while (p->next != NULL) {
        p = p->next;
    }
    p->next = node;
    return head;
}

int length(struct Node *head) {
    int count = 0;
    for (struct Node *p = head; p != NULL && p->next != NULL; p = p->next) {
        count++;
    }
    return count;
}

void clear(struct Node *head) {
    while (head != NULL) {
        struct Node *next = head->next;
        free(head);
        head = next;
    }
}

int main(void) {
    int n, x;
    struct Node *head = NULL;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &x);
        head = append(head, x);
    }
    printf("%d\n", length(head));
    clear(head);
    return 0;
}
