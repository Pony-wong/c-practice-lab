#include <stdio.h>

struct Node {
    int data;
    struct Node *next;
};

int main(void) {
    struct Node a = {1, NULL};
    struct Node b = {2, &a};
    struct Node c = {3, &b};
    for (struct Node *p = &c; p != NULL; p = p->next) {
        printf("%d ", p->data);
    }
    printf("\n");
    return 0;
}
