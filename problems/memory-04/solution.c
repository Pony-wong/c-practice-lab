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

struct Node *remove_one(struct Node *head, int x) {
    if (head == NULL) {
        return NULL;
    }
    if (head->data == x) {
        struct Node *next = head->next;
        free(head);
        return next;
    }
    struct Node *p = head;
    while (p->next != NULL && p->next->data != x) {
        p = p->next;
    }
    if (p->next != NULL) {
        struct Node *gone = p->next;
        p->next = gone->next;
        free(gone);
    }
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
    int n, x, target;
    struct Node *head = NULL;
    scanf("%d %d", &n, &target);
    for (int i = 0; i < n; i++) {
        scanf("%d", &x);
        head = append(head, x);
    }
    head = remove_one(head, target);
    show(head);
    clear(head);
    return 0;
}
