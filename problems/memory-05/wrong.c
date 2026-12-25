#include <stdio.h>
#include <stdlib.h>

struct Node {
    int data;
    struct Node *next;
};

struct Node *insert(struct Node *head, int x) {
    struct Node *node = malloc(sizeof(struct Node));
    node->data = x;
    if (head == NULL || x <= head->data) {
        node->next = head;
        return node;
    }
    struct Node *p = head;
    while (p->next != NULL && p->next->data < x) {
        p = p->next;
    }
    p->next = node;
    node->next = p->next;
    return head;
}

void show(struct Node *head) {
    if (head == NULL) {
        printf("empty");
    }
    for (struct Node *p = head; p != NULL; p = p->next) {
        printf("%d ", p->data);
    }
    printf("\n");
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
        head = insert(head, x);
    }
    show(head);
    clear(head);
    return 0;
}
