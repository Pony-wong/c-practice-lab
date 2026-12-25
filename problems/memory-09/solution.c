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

struct Node *reverse(struct Node *head) {
    struct Node *before = NULL, *p = head;
    while (p != NULL) {
        struct Node *next = p->next;
        p->next = before;
        before = p;
        p = next;
    }
    return before;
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
        head = append(head, x);
    }
    head = reverse(head);
    show(head);
    clear(head);
    return 0;
}
