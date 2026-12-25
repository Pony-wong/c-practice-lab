#include <stdio.h>

struct Node {
    int data;
    struct Node *next;
};

int main(void) {
    struct Node a = {1, NULL}, b = {2, NULL}, c = {3, NULL};
    a.next = &c;
    c.next = &b;
    struct Node *p = a.next;
    p->data += 10;
    printf("%d %d %d\n", a.data, a.next->data, a.next->next->data);
    a.next = p->next;
    for (p = &a; p != NULL; p = p->next) {
        printf("%d ", p->data);
    }
    printf("\n");
    return 0;
}
